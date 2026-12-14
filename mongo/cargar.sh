#!/usr/bin/env bash
# Carga los JSON generados por scripts/04_construir.py en MongoDB (Docker, como en los apuntes).
# Uso: ./mongo/cargar.sh <usuario> <password> [bd=hospitales] [contenedor=mongo]
set -euo pipefail
U=${1:?usuario}; P=${2:?password}; DB=${3:-hospitales}; C=${4:-mongo}
DIR="$(cd "$(dirname "$0")/.." && pwd)/data/processed/mongo"
for col in municipios especialidades centros; do
  docker cp "$DIR/$col.json" "$C:/tmp/$col.json"
  # --drop: la colección "oficial" se recrea idéntica en cada carga (idempotente).
  # Las pruebas CRUD hacerlas en una copia, p.ej. db.centros.aggregate([{$out:"centros_trabajo"}])
  docker exec "$C" mongoimport -u "$U" -p "$P" --authenticationDatabase admin \
    -d "$DB" -c "$col" --file "/tmp/$col.json" --jsonArray --drop
done
