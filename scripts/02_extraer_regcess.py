"""Extrae del registro de centros (F01) solo los centros seleccionados en manual/*.csv.
F01 NO trae el nombre del centro: trae centro_nro_registro, tipo, dependencia, municipio,
dirección, CP, coordenadas UTM y UNA FILA POR OFERTA ASISTENCIAL autorizada.

Uso:
  python scripts/02_extraer_regcess.py                    # extrae los centros de manual/
  python scripts/02_extraer_regcess.py --buscar Cestona   # busca candidatos por nombre de vía
"""
from __future__ import annotations

import argparse
import csv
from collections import OrderedDict

from comun import (INTERIM, MANUAL, RAW, clave_texto, diccionario_especialidades,
                   escribir_csv, escribir_json, leer_csv, ultima_carpeta)

try:
    from pyproj import Transformer
    UTM_A_WGS84 = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True)
except ImportError:  # pyproj es opcional
    UTM_A_WGS84 = None


def cargar_regcess():
    carpeta = ultima_carpeta(RAW / "regcess_madrid")
    ruta = carpeta / "centros_servicios_establecimientos_sanitarios.csv"
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    return filas, carpeta.name


def agrupar(filas):
    centros: dict[str, dict] = OrderedDict()
    for r in filas:
        cid = r["centro_nro_registro"].strip()
        c = centros.get(cid)
        if c is None:
            x, y = r["localizacion_coordenada_x"], r["localizacion_coordenada_y"]
            c = centros[cid] = {
                "regcess_id": cid,
                "tipo_regcess": r["centro_tipo"],
                "dependencia_funcional": r["dependecia_funcional"],   # (sic) así viene en el CSV
                "municipio_nombre": r["municipio_nombre"],
                "direccion": " ".join(p for p in [r["direccion_vial_tipo"], r["direccion_vial_nombre"],
                                                   r["direccion_vial_nro"]] if p).strip(),
                "direccion_info": r["direccion_informacon_adicional"],
                "cp": r["direccion_codigo_postal"],
                "utm_x": float(x) if x else None,
                "utm_y": float(y) if y else None,
                "ofertas": [],
            }
            if UTM_A_WGS84 and x and y:
                lon, lat = UTM_A_WGS84.transform(float(x), float(y))
                c["geo"] = {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]}
        oferta = r["oferta_asistecial"].strip()
        if oferta and oferta not in c["ofertas"]:
            c["ofertas"].append(oferta)
    return centros


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--buscar", help="texto a buscar en el nombre de la vía")
    ap.add_argument("--municipio")
    a = ap.parse_args()

    filas, fecha = cargar_regcess()
    centros = agrupar(filas)

    if a.buscar:
        k = clave_texto(a.buscar)
        for c in centros.values():
            if k in clave_texto(c["direccion"]) and (not a.municipio or clave_texto(a.municipio) == clave_texto(c["municipio_nombre"])):
                print(f"{c['regcess_id']:8} | {c['tipo_regcess'][:40]:40} | {c['dependencia_funcional'][:35]:35} | "
                      f"{c['municipio_nombre']} | {c['direccion']} | {c['cp']} | {len(c['ofertas'])} ofertas")
        return

    dic = diccionario_especialidades()
    seleccion = {}
    for fichero, campo in [("hospitales.csv", "hosp_id"), ("centros_especialidades.csv", "cep_id")]:
        for r in leer_csv(MANUAL / fichero):
            if r["regcess_id"]:
                seleccion[r["regcess_id"]] = r[campo]

    salida, ofertas, faltan = [], [], []
    for rid, id_practica in seleccion.items():
        c = centros.get(rid)
        if not c:
            faltan.append(rid)
            continue
        salida.append({"id_practica": id_practica, "fecha_version_regcess": fecha, **c})
        for o in c["ofertas"]:
            ofertas.append({"id_practica": id_practica, "regcess_id": rid, "oferta_publicada": o,
                            "esp_id_sugerido": dic.get(clave_texto(o), "")})

    escribir_json(INTERIM / "regcess_centros.json", salida)
    escribir_csv(INTERIM / "oferta_regcess.csv", ofertas)
    print(f"{len(salida)} centros extraídos, {len(ofertas)} ofertas -> data/interim/")
    if faltan:
        print("No encontrados en F01 (revisa regcess_id):", ", ".join(faltan))
    sin = sorted({o["oferta_publicada"] for o in ofertas if not o["esp_id_sugerido"]})
    print(f"{len(sin)} ofertas sin especialidad normalizada (añade sinónimos si te interesan):")
    for s in sin:
        print("   -", s)


if __name__ == "__main__":
    main()
