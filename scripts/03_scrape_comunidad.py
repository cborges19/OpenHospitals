"""Descarga y extrae datos de las fichas oficiales de comunidad.madrid (F03-F06).
Ficha /centros/<slug>: nombre, dirección, CP, municipio, distrito, lat/lon y centros dependientes.
Web /hospital/<codigo_web>/profesionales/servicios-medicos y servicios-quirurgicos.
El HTML se guarda en data/raw/comunidad_madrid/<fecha>/. Las salidas de data/interim/ son
propuestas para revisar y pasar a manual/ a mano.

Uso: python scripts/03_scrape_comunidad.py [--sin-servicios]
"""
from __future__ import annotations

import argparse
import json
import time

import requests
from bs4 import BeautifulSoup

from comun import (HOY, INTERIM, MANUAL, RAW, clave_texto, diccionario_especialidades,
                   escribir_csv, escribir_json, leer_csv)

BASE = "https://www.comunidad.madrid"
UA = {"User-Agent": "practica-bdnr-urjc/1.0 (uso academico)"}
PAUSA = 1.5  # segundos entre peticiones
DIR_RAW = RAW / "comunidad_madrid" / HOY


def get(url: str, nombre_raw: str) -> BeautifulSoup:
    cache = DIR_RAW / f"{nombre_raw}.html"
    if cache.exists():
        html = cache.read_text(encoding="utf-8")
    else:
        r = requests.get(url, headers=UA, timeout=60)
        r.raise_for_status()
        html = r.text
        DIR_RAW.mkdir(parents=True, exist_ok=True)
        cache.write_text(html, encoding="utf-8")
        time.sleep(PAUSA)
    return BeautifulSoup(html, "html.parser")


def campo(soup, nombre: str) -> str:
    el = soup.select_one(f"main .field--name-{nombre}") or soup.select_one(f".field--name-{nombre}")
    return el.get_text(" ", strip=True).rstrip(".") if el else ""


def ficha_centro(slug: str) -> dict:
    url = f"{BASE}/centros/{slug}"
    soup = get(url, f"centros__{slug}")
    ld = {}
    for s in soup.select('script[type="application/ld+json"]'):
        try:
            ld = json.loads(s.string or "{}")
            break
        except json.JSONDecodeError:
            pass
    geo = ld.get("geo") or {}
    dependientes = []
    for a in soup.select(".node--type-centers.node--view-mode-cards a.card-link"):
        href = a.get("href", "")
        if href.startswith("/centros/") and href != f"/centros/{slug}":
            dependientes.append(href.split("/centros/")[1])
    return {
        "slug": slug,
        "url": url,
        "fecha_consulta": HOY,
        "nombre": ld.get("name") or campo(soup, "title"),
        "tipo_portal": campo(soup, "term-center-types"),
        "direccion": campo(soup, "long-address"),
        "cp": campo(soup, "postal-code") or (ld.get("address") or {}).get("postalCode", ""),
        "municipio": campo(soup, "term-madrid-municipality"),
        "distrito": campo(soup, "district"),
        "lat": geo.get("latitude"),
        "lon": geo.get("longitude"),
        "dependientes": list(dict.fromkeys(dependientes)),
    }


def servicios(codigo_web: str, area: str, dic: dict) -> list[dict]:
    pagina = "servicios-medicos" if area == "medica" else "servicios-quirurgicos"
    url = f"{BASE}/hospital/{codigo_web}/profesionales/{pagina}"
    soup = get(url, f"hospital__{codigo_web}__{pagina}")
    main = soup.select_one("main") or soup
    filas = []
    for a in main.select(f'.field-content a[href*="/hospital/{codigo_web}/"]'):
        nombre = a.get_text(" ", strip=True)
        if not nombre:
            continue
        filas.append({"nombre_publicado": nombre, "area_publicada": area,
                      "esp_id_sugerido": dic.get(clave_texto(nombre), ""),
                      "url_servicio": BASE + a["href"] if a["href"].startswith("/") else a["href"],
                      "fuente_url": url, "fecha_consulta": HOY})
    return filas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-servicios", action="store_true")
    a = ap.parse_args()
    dic = diccionario_especialidades()

    hospitales = leer_csv(MANUAL / "hospitales.csv")
    ceps = leer_csv(MANUAL / "centros_especialidades.csv")

    fichas, vinc, oferta = [], [], []
    for h in hospitales:
        f = ficha_centro(h["slug_centros"])
        f["id_practica"] = h["hosp_id"]
        fichas.append(f)
        for dep in f["dependientes"]:
            vinc.append({"hosp_id": h["hosp_id"], "slug_dependiente": dep,
                         "es_cep": "centro-especialidades" in dep or "diagnostico-tratamiento" in dep,
                         "fuente_url": f["url"], "fecha_consulta": HOY})
        if not a.sin_servicios and h["codigo_web"]:
            for area in ("medica", "quirurgica"):
                try:
                    for s in servicios(h["codigo_web"], area, dic):
                        oferta.append({"hosp_id": h["hosp_id"], **s})
                except requests.HTTPError as e:
                    print(f"[aviso] {h['hosp_id']} {area}: {e} (revisa a mano la web del hospital)")
        print(f"[ok] {h['hosp_id']}: {len(f['dependientes'])} dependientes")

    for c in ceps:
        f = ficha_centro(c["slug_centros"])
        f["id_practica"] = c["cep_id"]
        fichas.append(f)
        print(f"[ok] {c['cep_id']}: {f['municipio']} / {f['distrito'] or '-'}")

    escribir_json(INTERIM / "fichas_comunidad.json", fichas)
    escribir_csv(INTERIM / "vinculaciones_portal.csv", vinc)
    escribir_csv(INTERIM / "oferta_hospital_portal.csv", oferta)
    print("\nRevisa data/interim/*.csv y copia a manual/ lo que vayas a usar (con su fuente_url).")


if __name__ == "__main__":
    main()
