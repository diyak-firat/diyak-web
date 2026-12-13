#!/usr/bin/env bash
# DİYAK yayın betiği (OPERASYON.md §6). main'in son halini canlıya alır.
#
#   sudo /opt/diyak/ops/yayinla.sh
#
# Bekleyen migration varsa, son YEDEK_SURESI_DK dakikada alınmış bir elle yedek olmadan DURUR:
#   sudo /opt/diyak/ops/yedekle.sh elle migration-oncesi
#
# Betik repodadır (ops/); repo sunucuda /opt/diyak olduğundan yolu /opt/diyak/ops/yayinla.sh'tir.
# Testi: ops/yayinla_test.sh (sahte docker ve git ile; CI'da çalışır).
#
# Gövde ana() içindedir: bash betiği satır satır okur; git checkout bu dosyayı değiştirse de
# çalışan yayın kendi okuduğu halle devam eder.

set -euo pipefail

DIYAK_DIZIN="${DIYAK_DIZIN:-/opt/diyak}"
YEDEK_DIZIN="${YEDEK_DIZIN:-/yedek}"
YEDEK_SURESI_DK="${YEDEK_SURESI_DK:-15}"
DAL="${DAL:-main}"

ana() {
  cd "$DIYAK_DIZIN"

  # Aynı anda iki yayın çalışmasın.
  exec 9> "$DIYAK_DIZIN/.yayin.kilit"
  if ! flock -n 9; then
    echo "DURDURULDU: başka bir yayın sürüyor." >&2
    exit 1
  fi

  local onceki
  onceki="$(git rev-parse --short HEAD)"
  git fetch --quiet origin
  git checkout --quiet --detach "origin/$DAL"
  local yeni
  yeni="$(git rev-parse --short HEAD)"
  echo "Sürüm: $onceki → $yeni"

  # Yeni kodla imajları derle (web ve gece aynı imajı kullanır; migration dosyaları imajın içinde).
  docker compose build

  if docker compose run --rm -T web python manage.py migrate --check > /dev/null 2>&1; then
    echo "Bekleyen migration yok."
  else
    echo "Bekleyen migration'lar:"
    docker compose run --rm -T web python manage.py migrate --plan

    local son_elle
    son_elle="$(find "$YEDEK_DIZIN" -maxdepth 1 -name 'elle_*.dump.age' -size +0 -mmin "-$YEDEK_SURESI_DK" -print -quit)"
    if [ -z "$son_elle" ]; then
      echo "DURDURULDU: son $YEDEK_SURESI_DK dakikada alınmış elle yedek yok. Canlıda hiçbir şey değişmedi." >&2
      echo "Önce: sudo $DIYAK_DIZIN/ops/yedekle.sh elle migration-oncesi" >&2
      echo "Kod $yeni sürümünde bekliyor; yedekten sonra betiği yeniden çalıştırın." >&2
      exit 1
    fi
    echo "Elle yedek bulundu: $son_elle"
  fi

  docker compose run --rm -T web python manage.py migrate --no-input
  docker compose up -d --remove-orphans

  # Panel ayağa kalktı mı? (Caddy'yi atlayarak doğrudan web'e; Host ve https başlığıyla.)
  local deneme
  for deneme in $(seq 1 30); do
    if docker compose exec -T web python -c "$(saglik_betigi)" > /dev/null 2>&1; then
      break
    fi
    if [ "$deneme" -eq 30 ]; then
      echo "HATA: panel 60 saniyede yanıt vermedi. Günlük: docker compose logs --tail 50 web" >&2
      echo "Geri dönmek için: OPERASYON.md §9-B (önceki sürüm: $onceki)" >&2
      exit 1
    fi
    sleep 2
  done

  docker compose run --rm -T web python manage.py check --deploy

  # Disk (25 GB, K-19): her derleme eski imajı etiketsiz bırakır, derleme önbelleği de birikir.
  # Yalnızca etiketsiz imajlar ve bir haftadan eski önbellek silinir. Geri dönüş eski imaja değil
  # git'e dayanır (§9-B: önceki sürümden yeniden derlenir); son haftanın önbelleği onu hızlı tutar.
  # Yalnızca başarılı yayından sonra çalışır; temizlik başarısız olsa da yayın başarılı sayılır.
  docker image prune -f > /dev/null || echo "UYARI: eski imajlar silinemedi." >&2
  docker builder prune -f --filter until=168h > /dev/null || echo "UYARI: derleme önbelleği temizlenemedi." >&2
  df -h "$DIYAK_DIZIN" | awk 'NR == 2 { print "Disk: " $5 " dolu, " $4 " boş." }'

  echo "Yayın tamamlandı ($yeni). Paneli ve bir kayıt formunu açıp kontrol edin."
  echo "Sorun olursa: OPERASYON.md §9-B (önceki sürüm: $onceki)"
}

saglik_betigi() {
  cat <<'PY'
import os, urllib.request
alan = os.environ["PANEL_ADRESI"].split("//", 1)[1]
istek = urllib.request.Request(
    "http://127.0.0.1:8000/api/saglik/", headers={"Host": alan, "X-Forwarded-Proto": "https"}
)
with urllib.request.urlopen(istek, timeout=5) as yanit:
    assert yanit.status == 200
PY
}

ana "$@"
