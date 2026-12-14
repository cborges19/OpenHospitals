"""Descarga las fuentes abiertas en data/raw/<fuente>/<AAAA-MM-DD>/ sin modificarlas.
Cada descarga guarda además un _meta.json con URL, fecha, tamaño y sha256 (trazabilidad).
"""
from __future__ import annotations

import hashlib
import json
import sys

import requests

from comun import HOY, RAW, escribir_json

UA = {"User-Agent": "practica-bdnr-urjc/1.0 (uso academico)"}

DESCARGAS = {
    "F01": ("regcess_madrid", "centros_servicios_establecimientos_sanitarios.csv",
            "https://datos.comunidad.madrid/dataset/d8a0a444-adf5-4c04-8999-0eac3de52cb7/resource/"
            "2948b4da-8b39-42b7-b667-779a5284f39d/download/centros_servicios_establecimientos_sanitarios.csv"),
    "F01c": ("regcess_madrid", "package_show.json",
             "https://datos.comunidad.madrid/api/3/action/package_show?id=centros_servicios_establecimientos_sanitarios"),
    "F10": ("cnh_ministerio", "CNH_2025.xlsx",
            "https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/docs/CNH_2025.xlsx"),
}


def descargar(fuente_id: str, carpeta: str, nombre: str, url: str) -> None:
    destino = RAW / carpeta / HOY
    destino.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, headers=UA, timeout=120)
    r.raise_for_status()
    (destino / nombre).write_bytes(r.content)
    meta = {
        "fuente_id": fuente_id, "url": url, "fichero": nombre, "fecha_descarga": HOY,
        "bytes": len(r.content), "sha256": hashlib.sha256(r.content).hexdigest(),
        "last_modified_http": r.headers.get("Last-Modified"),
    }
    if nombre == "package_show.json":
        meta["metadata_modified_dataset"] = json.loads(r.content)["result"]["metadata_modified"]
    escribir_json(destino / f"{nombre}._meta.json", meta)
    print(f"[ok] {fuente_id} -> {destino / nombre} ({len(r.content):,} bytes)")


def main() -> int:
    errores = 0
    for fid, (carpeta, nombre, url) in DESCARGAS.items():
        try:
            descargar(fid, carpeta, nombre, url)
        except Exception as e:  # noqa: BLE001
            errores += 1
            print(f"[ERROR] {fid}: {e}. Descárgalo a mano en data/raw/{carpeta}/{HOY}/{nombre}")
    print("\nDistritos (F09): descarga el ZIP/SHP desde https://datos.madrid.es/dataset/300497-0-distritos-municipales-madrid"
          f"\n  y descomprímelo en data/raw/madrid_distritos/{HOY}/ (opcional, para comprobar el distrito por coordenadas)")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
