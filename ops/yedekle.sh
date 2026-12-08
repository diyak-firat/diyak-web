#!/usr/bin/env bash
# DİYAK yedeği: veritabanı ve yüklenen dosyalar (OPERASYON.md §5).
# Kullanım: yedekle.sh <saatlik|gunluk|aylik|elle> [not]
#   örnek:  sudo /opt/diyak/ops/yedekle.sh elle migration-oncesi
#
# Üretilen dosyalar (/yedek altında, age ile şifreli; diske hiç şifresiz yazılmaz):
#   <tür>_<tarih>[_not].dump.age        veritabanı (pg_dump, her türde)
#   <tür>_<tarih>[_not].medya.tar.age   media volume'ü: fotoğraf, kapak, PDF (saatlikte yok)
#
# Betik repodadır (ops/); repo sunucuda /opt/diyak olduğundan yolu /opt/diyak/ops/yedekle.sh'tir.
# Testi: ops/yedekle_test.sh (sahte docker ve age ile; CI'da çalışır).
set -euo pipefail
umask 027

DIYAK_DIZIN="${DIYAK_DIZIN:-/opt/diyak}"
OPS="${OPS:-$DIYAK_DIZIN/ops}"
YEDEK_DIZIN="${YEDEK_DIZIN:-/yedek}"

ana() {
  local tur="${1:-}"
  case "$tur" in saatlik|gunluk|aylik|elle) ;; *)
    echo "Kullanım: yedekle.sh <saatlik|gunluk|aylik|elle> [not]" >&2; exit 2 ;;
  esac
  local not_
  not_="$(printf '%s' "${2:-}" | tr 'A-Z ' 'a-z-' | tr -cd 'a-z0-9-')"   # dosya adına güvenli hale getir

  # shellcheck source=/dev/null
  source "$OPS/yedek.env"          # UZAK, IZLEME_URL_SAATLIK, IZLEME_URL_GUNLUK, ...
  [ -s "$OPS/alicilar.txt" ] || { echo "alicilar.txt yok veya boş (bölüm 4)" >&2; exit 1; }

  local ad
  ad="${tur}_$(date +%Y-%m-%d_%H%M)${not_:+_$not_}"
  cd "$DIYAK_DIZIN"

  # 1. Veritabanı
  sifreli_yaz "$ad.dump.age" docker compose exec -T db pg_dump -U diyak -Fc diyak

  # 2. Yüklenen dosyalar (saatlikte değil: seyrek değişir). Web konteyneri kapalıyken de çalışır
  #    (--no-deps ile geçici konteyner). Arşiv yolları media/ köküne göredir (geri yükleme: §9-C).
  if [ "$tur" != saatlik ]; then
    sifreli_yaz "$ad.medya.tar.age" medya_arsivi
  fi

  # 3. Uzak depo tanımlıysa sunucu dışına kopyala
  #    (Başlangıç döneminde UZAK boştur; sunucu dışındaki kopya bilgisayarlara çekilir, bölüm 7)
  if [ -n "${UZAK:-}" ]; then
    rclone copy "$YEDEK_DIZIN" "$UZAK" --include "$ad.*"
  fi

  # 4. Süresi dolanları sil (sunucuda ve varsa uzak depoda); veritabanı ve dosya yedeği birlikte
  temizle 'saatlik_*' 2
  temizle 'gunluk_*'  14
  temizle 'elle_*'    30
  temizle 'aylik_*'   186

  # 5. "Yedek alındı" sinyali
  # ${tur^^} kullanılmaz: Türkçe yerel ayarda "saatlik" → "SAATLİK" olur (geçersiz değişken adı).
  local izleme
  izleme="IZLEME_URL_$(printf '%s' "$tur" | LC_ALL=C tr '[:lower:]' '[:upper:]')"
  if [ -n "${!izleme:-}" ]; then
    curl -fsS -m 10 --retry 3 "${!izleme}" > /dev/null || true
  fi

  echo "Yedek hazır: $YEDEK_DIZIN/$ad.*"
}

# sifreli_yaz <dosya adı> <komut...>: komutun çıktısını şifreleyip yarım kalmadan /yedek'e koyar.
sifreli_yaz() {
  local hedef="$1"; shift
  local gecici
  gecici="$(mktemp "$YEDEK_DIZIN/.yarim.XXXXXX")"
  # shellcheck disable=SC2064  # yol şimdi sabitlenir
  trap "rm -f '$gecici'" EXIT
  "$@" | age -R "$OPS/alicilar.txt" > "$gecici"
  [ -s "$gecici" ] || { echo "Yedek boş çıktı: $hedef" >&2; exit 1; }
  # mktemp 600 ile açar; yedekleri bilgisayarlara çeken yedekci kullanıcısı (yedek grubu) okuyabilmeli (§7).
  chmod 640 "$gecici"
  mv "$gecici" "$YEDEK_DIZIN/$hedef"
  if getent group yedek > /dev/null; then chgrp yedek "$YEDEK_DIZIN/$hedef"; fi
  trap - EXIT
}

medya_arsivi() {
  # tar 1 ile çıkarsa (okunurken değişen dosya, ör. o an yüklenen görsel) arşiv yine geçerlidir.
  docker compose run --rm --no-deps -T --entrypoint tar web -C /app/media -cf - . || [ $? -eq 1 ]
}

temizle() {
  find "$YEDEK_DIZIN" -maxdepth 1 -name "$1" -mtime "+$2" -delete
  if [ -n "${UZAK:-}" ]; then
    rclone delete "$UZAK" --include "$1" --min-age "${2}d"
  fi
}

ana "$@"
