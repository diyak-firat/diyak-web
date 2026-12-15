#!/usr/bin/env bash
# DİYAK geri yükleme provası (OPERASYON.md §8). Geliştiricinin bilgisayarında çalışır, sunucuya ve
# canlı veritabanına dokunmaz: yedeği geçici bir PostgreSQL konteynerine yükler, yalnızca tablo ve
# kayıt sayılarını yazar; bitince (hata olsa da) konteyneri siler. İçinde kişisel veri olduğu için
# kayıtların kendisi ekrana yazılmaz.
#
# Kullanım:
#   ops/geri_yukleme_provasi.sh                         # en yeni günlük yedek
#   ops/geri_yukleme_provasi.sh ~/diyak-yedek/aylik_2027-01-01_0330.dump.age
#
# Ortam değişkenleri (isteğe bağlı):
#   ANAHTAR   parolalı gizli anahtar   (varsayılan ~/diyak-yedek-anahtari.age, §4)
#   YEDEKLER  çekilen yedeklerin yeri  (varsayılan ~/diyak-yedek, §7)
#
# age, anahtar parolasını iki kez sorar: veritabanı ve dosya arşivi için.
set -euo pipefail

ANAHTAR="${ANAHTAR:-$HOME/diyak-yedek-anahtari.age}"
YEDEKLER="${YEDEKLER:-$HOME/diyak-yedek}"
K=diyak-prova
TABLOLAR=(
  django_migrations
  accounts_kullanici
  accounts_rolatamasi
  formlar_form
  formlar_yanit
  formlar_aydinlatmametni
  denetim_islemkaydi
)

hata() { echo "HATA: $*" >&2; exit 1; }

command -v age >/dev/null || hata "age kurulu değil."
command -v docker >/dev/null || hata "docker kurulu değil."
[ -f "$ANAHTAR" ] || hata "Anahtar bulunamadı: $ANAHTAR (ANAHTAR=... ile verin)."

if [ $# -ge 1 ]; then
  YEDEK="$1"
else
  # shellcheck disable=SC2012  # dosya adları betiğin ürettiği biçimde, boşluk içermez
  YEDEK="$(ls -t "$YEDEKLER"/gunluk_*.dump.age 2>/dev/null | head -n 1 || true)"
fi
[ -n "$YEDEK" ] && [ -f "$YEDEK" ] || hata "Yedek bulunamadı (${YEDEK:-$YEDEKLER/gunluk_*.dump.age})."
case "$YEDEK" in *.dump.age) ;; *) hata "Veritabanı yedeği .dump.age ile biter: $YEDEK" ;; esac
MEDYA="${YEDEK%.dump.age}.medya.tar.age"

sql() { docker exec "$K" psql -U postgres -d diyak -tAc "$1"; }

trap 'docker rm -f "$K" >/dev/null 2>&1 || true' EXIT
docker rm -f "$K" >/dev/null 2>&1 || true

echo "Prova yedeği: $(basename "$YEDEK")"
docker run -d --name "$K" -e POSTGRES_PASSWORD=prova postgres:17 >/dev/null
until docker exec "$K" pg_isready -U postgres -q 2>/dev/null; do sleep 1; done
sleep 2  # ilk açılışta PostgreSQL bir kez yeniden başlar
docker exec "$K" createdb -U postgres diyak

echo "Veritabanı açılıyor (anahtar parolası 1/2):"
age -d -i "$ANAHTAR" "$YEDEK" | docker exec -i "$K" pg_restore -U postgres -d diyak --no-owner --exit-on-error

echo
echo "Tablo sayısı: $(sql "select count(*) from information_schema.tables where table_schema='public'")"
for t in "${TABLOLAR[@]}"; do
  printf '  %-26s %s\n' "$t" "$(sql "select count(*) from $t" 2>/dev/null || echo YOK)"
done

echo
if [ -f "$MEDYA" ]; then
  echo "Dosya arşivi açılıyor (anahtar parolası 2/2):"
  liste="$(age -d -i "$ANAHTAR" "$MEDYA" | tar -tf -)"
  echo "Arşivdeki dosya sayısı: $(printf '%s\n' "$liste" | grep -c '[^/]$' || true)"
else
  echo "UYARI: dosya arşivi yok: $(basename "$MEDYA")"
fi

echo
echo "Prova tamam; geçici veritabanı siliniyor. Sonucu STATUS.md'deki Operasyon kayıtlarına yazın."
