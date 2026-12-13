#!/usr/bin/env bash
# ops/yayinla.sh testi: gerçek docker ve git yerine çağrıları kaydeden sahte komutlar kullanır.
# Sunucuya, Docker'a veya ağa dokunmaz.   Çalıştırma: bash ops/yayinla_test.sh
set -euo pipefail

BETIK="$(cd "$(dirname "$0")" && pwd)/yayinla.sh"
KOK="$(mktemp -d)"
trap 'rm -rf "$KOK"' EXIT
BASARISIZ=0

hazirla() {
  rm -rf "${KOK:?}/sunucu" "${KOK:?}/yedek" "${KOK:?}/bin" "${KOK:?}/kayit"
  mkdir -p "$KOK/sunucu" "$KOK/yedek" "$KOK/bin"
  : > "$KOK/kayit"
  # Sahte git: sürüm sorulunca iki farklı commit döndürür.
  cat > "$KOK/bin/git" <<'SH'
#!/usr/bin/env bash
echo "git $*" >> "$KAYIT"
if [ "$1" = rev-parse ]; then
  if grep -q "^git checkout" "$KAYIT"; then echo yeni123; else echo eski456; fi
fi
SH
  # Sahte docker: "migrate --check" STUB_BEKLEYEN=1 ise başarısız (bekleyen migration var),
  # sağlık denetimi STUB_SAGLIK=0 ise başarısız.
  cat > "$KOK/bin/docker" <<'SH'
#!/usr/bin/env bash
echo "docker $*" >> "$KAYIT"
case "$*" in
  *"migrate --check"*) [ "${STUB_BEKLEYEN:-0}" = 1 ] && exit 1 ;;
  *"exec -T web python -c"*) [ "${STUB_SAGLIK:-1}" = 1 ] || exit 1 ;;
  *prune*) [ "${STUB_TEMIZLIK:-1}" = 1 ] || exit 1 ;;
esac
exit 0
SH
  printf '#!/usr/bin/env bash\nexit 0\n' > "$KOK/bin/sleep"
  chmod +x "$KOK/bin/"*
}

calistir() {
  # $1: beklenen çıkış kodu, $2: açıklama; ortam değişkenleri çağırandan gelir.
  local beklenen="$1" ad="$2" kod=0
  PATH="$KOK/bin:$PATH" KAYIT="$KOK/kayit" DIYAK_DIZIN="$KOK/sunucu" YEDEK_DIZIN="$KOK/yedek" \
    bash "$BETIK" > "$KOK/cikti" 2>&1 || kod=$?
  if [ "$kod" != "$beklenen" ]; then
    echo "BAŞARISIZ: $ad (çıkış $kod, beklenen $beklenen)"; cat "$KOK/cikti"; BASARISIZ=1; return 1
  fi
}

var() { grep -q -- "$1" "$KOK/kayit" || { echo "BAŞARISIZ: $2 (çağrı yok: $1)"; BASARISIZ=1; }; }
yok() { ! grep -q -- "$1" "$KOK/kayit" || { echo "BAŞARISIZ: $2 (beklenmeyen çağrı: $1)"; BASARISIZ=1; }; }
ciktida() { grep -q -- "$1" "$KOK/cikti" || { echo "BAŞARISIZ: $2 (çıktıda yok: $1)"; BASARISIZ=1; }; }

# 1. Bekleyen migration yok: yedek istenmez, migrate ve up çalışır.
hazirla
STUB_BEKLEYEN=0 calistir 0 "migration yok" && {
  var "migrate --no-input" "migration yok: migrate"
  var "up -d" "migration yok: up"
  var "check --deploy" "migration yok: check --deploy"
  var "image prune -f" "migration yok: eski imajlar silinir"
  var "builder prune -f --filter until=168h" "migration yok: eski derleme önbelleği silinir"
  ciktida "Disk:" "migration yok: disk durumu yazılır"
  ciktida "eski456 → yeni123" "sürüm satırı"
}

# 2. Bekleyen migration var, elle yedek yok: durur, canlıya dokunmaz.
hazirla
STUB_BEKLEYEN=1 calistir 1 "yedeksiz migration" && {
  yok "migrate --no-input" "yedeksiz: migrate çalışmamalı"
  yok "up -d" "yedeksiz: up çalışmamalı"
  yok "prune" "yedeksiz: temizlik çalışmamalı"
  ciktida "DURDURULDU" "yedeksiz: uyarı"
}

# 3. Bekleyen migration var, taze elle yedek var: devam eder.
hazirla
echo veri > "$KOK/yedek/elle_2026-12-08_1400_migration-oncesi.dump.age"
STUB_BEKLEYEN=1 calistir 0 "taze yedek" && {
  var "migrate --plan" "taze yedek: plan gösterilir"
  var "migrate --no-input" "taze yedek: migrate"
}

# 4. Yedek 20 dakika önce alınmış: durur.
hazirla
echo veri > "$KOK/yedek/elle_eski.dump.age"
touch -d '20 minutes ago' "$KOK/yedek/elle_eski.dump.age"
STUB_BEKLEYEN=1 calistir 1 "eski yedek" && yok "migrate --no-input" "eski yedek: migrate çalışmamalı"

# 5. Yedek dosyası boş: durur.
hazirla
: > "$KOK/yedek/elle_bos.dump.age"
STUB_BEKLEYEN=1 calistir 1 "boş yedek" && yok "migrate --no-input" "boş yedek: migrate çalışmamalı"

# 6. Saatlik yedek elle yedek yerine geçmez.
hazirla
echo veri > "$KOK/yedek/saatlik_2026-12-08_1400.dump.age"
STUB_BEKLEYEN=1 calistir 1 "saatlik yedek" && yok "migrate --no-input" "saatlik yedek: migrate çalışmamalı"

# 7. Yalnızca dosya arşivi (medya) elle yedeği veritabanı yedeği yerine geçmez.
hazirla
echo veri > "$KOK/yedek/elle_2026-12-08_1400_migration-oncesi.medya.tar.age"
STUB_BEKLEYEN=1 calistir 1 "yalnızca medya yedeği" && yok "migrate --no-input" "medya yedeği: migrate çalışmamalı"

# 8. Panel ayağa kalkmazsa hata verir ve geri dönüş sürümünü söyler.
hazirla
STUB_BEKLEYEN=0 STUB_SAGLIK=0 calistir 1 "sağlık denetimi" && {
  ciktida "önceki sürüm: eski456" "sağlık: geri dönüş bilgisi"
  yok "prune" "sağlık: başarısız yayından sonra temizlik çalışmamalı"
}

# 8b. Temizlik başarısız olsa da yayın başarılıdır.
hazirla
STUB_BEKLEYEN=0 STUB_TEMIZLIK=0 calistir 0 "temizlik hatası" && {
  ciktida "UYARI: eski imajlar silinemedi" "temizlik hatası: uyarı"
  ciktida "Yayın tamamlandı" "temizlik hatası: yayın tamam"
}

# 9. Aynı anda ikinci yayın başlamaz.
hazirla
exec 8> "$KOK/sunucu/.yayin.kilit"
flock -n 8
STUB_BEKLEYEN=0 calistir 1 "eş zamanlı yayın" && yok "git fetch" "eş zamanlı: hiçbir şey yapılmamalı"
exec 8>&-

if [ "$BASARISIZ" = 0 ]; then echo "yayinla.sh: tüm denemeler geçti"; else exit 1; fi
