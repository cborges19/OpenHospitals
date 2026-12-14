"""Utilidades comunes: rutas, normalización de texto y diccionario de especialidades."""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
INTERIM = RAIZ / "data" / "interim"
PROCESSED = RAIZ / "data" / "processed"
MANUAL = RAIZ / "manual"
NEO4J_IMPORT = RAIZ / "neo4j" / "import"

HOY = dt.date.today().isoformat()


def clave_texto(s: str) -> str:
    """Clave de comparación: minúsculas, sin tildes, sin signos y espacios simples."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def leer_csv(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def escribir_csv(ruta: Path, filas: list[dict], campos: list[str] | None = None) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    campos = campos or (list(filas[0].keys()) if filas else [])
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def escribir_json(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def diccionario_especialidades() -> dict[str, str]:
    """Devuelve {clave_texto(sinónimo): esp_id} a partir de manual/especialidades.csv."""
    dic: dict[str, str] = {}
    for r in leer_csv(MANUAL / "especialidades.csv"):
        for nombre in [r["nombre_normalizado"], *r["sinonimos"].split("|")]:
            if nombre.strip():
                k = clave_texto(nombre)
                if k in dic and dic[k] != r["esp_id"]:
                    raise ValueError(f"Sinónimo ambiguo '{nombre}': {dic[k]} y {r['esp_id']}")
                dic[k] = r["esp_id"]
    return dic


def ultima_carpeta(base: Path) -> Path:
    """Carpeta de fecha más reciente dentro de data/raw/<fuente>/."""
    fechas = sorted(p for p in base.iterdir() if p.is_dir())
    if not fechas:
        raise FileNotFoundError(f"No hay descargas en {base}. Ejecuta 01_descargar.py")
    return fechas[-1]
