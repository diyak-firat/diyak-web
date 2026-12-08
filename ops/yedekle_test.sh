#!/usr/bin/env bash
# ops/yedekle.sh testi: docker, age ve curl yerine çağrıları kaydeden sahte komutlar kullanır.
# Veritabanına, Docker'a veya ağa dokunmaz.   Çalıştırma: bash ops/yedekle_test.sh
set -euo pipefail

BETIK="$(cd "$(dirname "$0")" && pwd)/yedekle.sh"
KOK="$(mktemp -d)"
trap 'rm -rf "$KOK"' EXIT
BASARISIZ=0

hazirla() {
  rm -rf "${KOK:?}/sunucu" "${KOK:?}/yedek" "${KOK:?}/bin" "${KOK:?}/kayit"
  mkdir -p "$KOK/sunucu/ops" "$KOK/yedek" "$KOK/bin"
  : > "$KOK/kayit"
  echo "age1deneme" > "$KOK/sunucu/ops/alicilar.txt"
  printf 'UZAK=""\nIZLEME_URL_GUNLUK="https://izleme.ornek.org/gunluk"\n' > "$KOK/sunucu/ops/yedek.env"
  # Sahte docker: pg_dump ve tar için sabit içerik üretir; STUB_* ile hata canlandırılır.
  cat > "$KOK/bin/docker" <<'SH'
#!/usr/bin/env bash
echo "docker $*" >> "$KAYIT"
case "$*" in
  *pg_dump*) [ "${STUB_DUMP_BOS:-0}" = 1 ] || printf 'PGDMP-veri'; exit "${STUB_DUMP_KOD:-0}" ;;
  *"--entrypoint tar"*) printf 'TAR-veri'; exit "${STUB_TAR_KOD:-0}" ;;
esac
SH
  # Sahte age: şifrelemeden geçirir (içerik doğrulanabilsin diye).
  cat > "$KOK/bin/age" <<'SH'
#!/usr/bin/env bash
echo "age $*" >> "$KAYIT"
cat
SH
  cat > "$KOK/bin/curl" <<'SH'
#!/usr/bin/env bash
echo "curl $*" >> "$KAYIT"
SH
  chmod +x "$KOK/bin/"*
}

calistir() {
  local beklenen="$1" ad="$2" kod=0; shift 2
  PATH="$KOK/bin:$PATH" KAYIT="$KOK/kayit" DIYAK_DIZIN="$KOK/sunucu" YEDEK_DIZIN="$KOK/yedek" \
    bash "$BETIK" "$@" > "$KOK/cikti" 2>&1 || kod=$?
  if [ "$kod" != "$beklenen" ]; then
    echo "BAŞARISIZ: $ad (çıkış $kod, beklenen $beklenen)"; cat "$KOK/cikti"; BASARISIZ=1; return 1
  fi
}

dosyalar() { (cd "$KOK/yedek" && find . -maxdepth 1 -type f -printf '%f\n' | sed 's/_[0-9-]*_[0-9]*/_T/' | sort | tr '\n' ' '); }
esit() { [ "$1" = "$2" ] || { echo "BAŞARISIZ: $3"; echo "  beklenen: $2"; echo "  bulunan:  $1"; BASARISIZ=1; }; }
var() { grep -q -- "$1" "$KOK/kayit" || { echo "BAŞARISIZ: $2 (çağrı yok: $1)"; BASARISIZ=1; }; }
yok() { ! grep -q -- "$1" "$KOK/kayit" || { echo "BAŞARISIZ: $2 (beklenmeyen çağrı: $1)"; BASARISIZ=1; }; }

# 1. Elle yedek: veritabanı ve dosya arşivi, notlu adla; içerik şifrelemeden geçmiş.
hazirla
calistir 0 "elle yedek" elle "Migration Öncesi" && {
  esit "$(dosyalar)" "elle_T_migration-ncesi.dump.age elle_T_migration-ncesi.medya.tar.age " "elle: iki dosya"
  esit "$(cat "$KOK"/yedek/*.dump.age)" "PGDMP-veri" "elle: veritabanı içeriği"
  esit "$(cat "$KOK"/yedek/*.medya.tar.age)" "TAR-veri" "elle: arşiv içeriği"
  var "age -R $KOK/sunucu/ops/alicilar.txt" "elle: alıcılarla şifreleme"
  esit "$(stat -c %a "$KOK"/yedek/*.dump.age "$KOK"/yedek/*.medya.tar.age | tr '\n' ' ')" "640 640 " "elle: yedek grubu okuyabilmeli"
  var "run --rm --no-deps -T --entrypoint tar web -C /app/media -cf - ." "elle: media arşivi"
}

# 2. Saatlik yedekte dosya arşivi yok.
hazirla
calistir 0 "saatlik" saatlik && {
  esit "$(dosyalar)" "saatlik_T.dump.age " "saatlik: yalnızca veritabanı"
  yok "entrypoint tar" "saatlik: tar çalışmamalı"
}

# 3. Günlük yedek izleme servisine bildirir.
hazirla
calistir 0 "günlük" gunluk && var "curl -fsS -m 10 --retry 3 https://izleme.ornek.org/gunluk" "günlük: izleme sinyali"

# 4. Geçersiz tür: hiçbir şey yapılmaz.
hazirla
calistir 2 "geçersiz tür" haftalik && esit "$(dosyalar)" "" "geçersiz tür: dosya yok"

# 5. Veritabanı yedeği boş: hata, yarım dosya kalmaz, arşive geçilmez, sinyal gitmez.
hazirla
STUB_DUMP_BOS=1 calistir 1 "boş dump" gunluk && {
  esit "$(dosyalar)" "" "boş dump: dosya kalmamalı"
  yok "entrypoint tar" "boş dump: tar çalışmamalı"
  yok "curl" "boş dump: sinyal gitmemeli"
}

# 6. pg_dump hata verirse (veri yazmış olsa da) yedek sayılmaz.
hazirla
STUB_DUMP_KOD=1 calistir 1 "pg_dump hatası" gunluk && esit "$(dosyalar)" "" "pg_dump hatası: dosya kalmamalı"

# 7. tar 1 ile çıkarsa (okunurken değişen dosya) arşiv geçerli; 2 ile çıkarsa hata ve yarım arşiv kalmaz.
hazirla
STUB_TAR_KOD=1 calistir 0 "tar uyarısı" gunluk && esit "$(dosyalar)" "gunluk_T.dump.age gunluk_T.medya.tar.age " "tar uyarısı: iki dosya"
hazirla
STUB_TAR_KOD=2 calistir 1 "tar hatası" gunluk && {
  esit "$(dosyalar)" "gunluk_T.dump.age " "tar hatası: yalnızca veritabanı yedeği"
  yok "curl" "tar hatası: sinyal gitmemeli"
}

# 8. Saklama süresi: 15 günlük günlük yedekler (ikisi de) silinir, 13 günlükler ve aylıklar kalır.
hazirla
for ad in gunluk_eski.dump.age gunluk_eski.medya.tar.age gunluk_yeni.dump.age aylik_eski.dump.age; do
  echo veri > "$KOK/yedek/$ad"
done
touch -d '15 days ago' "$KOK/yedek/gunluk_eski.dump.age" "$KOK/yedek/gunluk_eski.medya.tar.age"
touch -d '13 days ago' "$KOK/yedek/gunluk_yeni.dump.age"
touch -d '100 days ago' "$KOK/yedek/aylik_eski.dump.age"
calistir 0 "saklama" saatlik && {
  [ ! -e "$KOK/yedek/gunluk_eski.dump.age" ] && [ ! -e "$KOK/yedek/gunluk_eski.medya.tar.age" ] \
    || { echo "BAŞARISIZ: saklama: eski günlükler silinmeli"; BASARISIZ=1; }
  [ -e "$KOK/yedek/gunluk_yeni.dump.age" ] && [ -e "$KOK/yedek/aylik_eski.dump.age" ] \
    || { echo "BAŞARISIZ: saklama: yeni günlük ve aylık kalmalı"; BASARISIZ=1; }
}

# 9. Alıcı anahtarı yoksa şifresiz yedek alınmaz.
hazirla
: > "$KOK/sunucu/ops/alicilar.txt"
calistir 1 "alıcı yok" elle && { esit "$(dosyalar)" "" "alıcı yok: dosya yok"; yok "pg_dump" "alıcı yok: dump alınmamalı"; }

if [ "$BASARISIZ" = 0 ]; then echo "yedekle.sh: tüm denemeler geçti"; else exit 1; fi
