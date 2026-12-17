"""
Genera los JSON para MongoDB y los CSV para Neo4j a partir de los datos en manual/.
También comprueba que las referencias y los mínimos del enunciado estén bien.
"""

import json
import sys
from collections import defaultdict

from comun import (
    INTERIM,
    MANUAL,
    NEO4J_IMPORT,
    PROCESSED,
    clave_texto,
    escribir_csv,
    escribir_json,
    leer_csv,
)

COD_MADRID = "28079"


def cargar_json(ruta, defecto):
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    return defecto


def main():
    hosp = leer_csv(MANUAL / "hospitales.csv")
    ceps = leer_csv(MANUAL / "centros_especialidades.csv")
    vinc = leer_csv(MANUAL / "vinculaciones.csv")
    esps = leer_csv(MANUAL / "especialidades.csv")
    of_h = leer_csv(MANUAL / "oferta_hospital.csv")
    of_c = leer_csv(MANUAL / "oferta_cep.csv")

    munis = {m["cod_ine"]: m["nombre"] for m in leer_csv(MANUAL / "municipios.csv")}
    dists = {
        d["cod_distrito"].zfill(2): d["nombre"]
        for d in leer_csv(MANUAL / "distritos_madrid.csv")
    }
    esp_by_id = {e["esp_id"]: e for e in esps}

    regcess = {c["id_practica"]: c for c in cargar_json(INTERIM / "regcess_centros.json", [])}
    fichas = {f["id_practica"]: f for f in cargar_json(INTERIM / "fichas_comunidad.json", [])}

    errores = []
    avisos = []
    ids_hosp = {h["hosp_id"] for h in hosp}
    ids_cep = {c["cep_id"] for c in ceps}

    # Comprobar IDs duplicados
    for nombre, filas, campo in [
        ("hospitales", hosp, "hosp_id"),
        ("centros", ceps, "cep_id"),
        ("especialidades", esps, "esp_id"),
    ]:
        vistos = set()
        for f in filas:
            if f[campo] in vistos:
                errores.append(f"ID duplicado en {nombre}: {f[campo]}")
            vistos.add(f[campo])

    # Comprobar especialidades duplicadas por nombre parecido
    claves_nombre = defaultdict(list)
    for e in esps:
        claves_nombre[clave_texto(e["nombre_normalizado"])].append(e["esp_id"])
    for ids in claves_nombre.values():
        if len(ids) > 1:
            errores.append(f"Especialidades duplicadas por escritura: {ids}")

    # Integridad en vinculaciones
    for v in vinc:
        if v["cep_id"] not in ids_cep:
            errores.append(f"vinculaciones: cep_id desconocido {v['cep_id']}")
        if v["hosp_id"] not in ids_hosp:
            errores.append(f"vinculaciones: hosp_id desconocido {v['hosp_id']}")
        if not v["fuente_url"]:
            errores.append(f"vinculación sin fuente: {v['cep_id']} -> {v['hosp_id']}")

    # Integridad en oferta de hospitales
    pares_vistos = set()
    for o in of_h:
        if o["hosp_id"] not in ids_hosp:
            errores.append(f"oferta_hospital: hosp_id desconocido {o['hosp_id']}")
        if o["esp_id"] not in esp_by_id:
            errores.append(f"oferta_hospital: esp_id desconocido {o['esp_id']}")
        if o["area_publicada"] not in ("medica", "quirurgica"):
            errores.append(f"área no válida en oferta_hospital: {o}")
        if not o["fuente_url"]:
            errores.append(f"oferta sin fuente: {o['hosp_id']}/{o['esp_id']}")
        par = (o["hosp_id"], o["esp_id"])
        if par in pares_vistos:
            errores.append(f"oferta duplicada: {o['hosp_id']}/{o['esp_id']}")
        pares_vistos.add(par)

    # Integridad en oferta de CEPs
    for o in of_c:
        if o["cep_id"] not in ids_cep:
            errores.append(f"oferta_cep: cep_id desconocido {o['cep_id']}")
        if o["esp_id"] not in esp_by_id:
            errores.append(f"oferta_cep: esp_id desconocido {o['esp_id']}")
        if not o["fuente_url"]:
            errores.append(f"oferta_cep sin fuente: {o['cep_id']}/{o['esp_id']}")

    for c in hosp + ceps:
        cid = c.get("hosp_id") or c.get("cep_id")
        if c["cod_ine"] not in munis:
            errores.append(f"{cid}: cod_ine {c['cod_ine']} no está en municipios.csv")

    # Revisar diferencias entre fuentes (solo avisos, para la memoria)
    for c in hosp + ceps:
        cid = c.get("hosp_id") or c.get("cep_id")
        f = fichas.get(cid)
        r = regcess.get(cid)

        if f and c.get("cod_distrito") and f.get("distrito"):
            dist_manual = dists.get(c["cod_distrito"].zfill(2), "")
            if clave_texto(dist_manual) != clave_texto(f["distrito"]):
                avisos.append(f"{cid}: distrito manual '{dist_manual}' != portal '{f['distrito']}'")

        if r and f and r.get("cp") and f.get("cp") and str(r["cp"]) != str(f["cp"]):
            avisos.append(f"{cid}: CP registro {r['cp']} != portal {f['cp']}")

        if not c["regcess_id"]:
            avisos.append(f"{cid}: sin nº de registro en F01")

        if r and r["dependencia_funcional"] != "Servicios o Institutos de Salud de las CC.AA":
            avisos.append(f"{cid}: F01 indica dependencia '{r['dependencia_funcional']}'")

    ruta_vinc_portal = INTERIM / "vinculaciones_portal.csv"
    vinc_portal = leer_csv(ruta_vinc_portal) if ruta_vinc_portal.exists() else []
    slug_cep = {c["slug_centros"]: c["cep_id"] for c in ceps}
    pares_portal = {(slug_cep.get(v["slug_dependiente"]), v["hosp_id"]) for v in vinc_portal}
    if vinc_portal:
        for v in vinc:
            if (v["cep_id"], v["hosp_id"]) not in pares_portal:
                avisos.append(f"Vinculación {v['cep_id']}->{v['hosp_id']} no sale en la ficha descargada")

    # Funciones auxiliares para montar los documentos de MongoDB
    def montar_ubicacion(c):
        cid = c.get("hosp_id") or c.get("cep_id")
        cod_d = c.get("cod_distrito", "").zfill(2) if c.get("cod_distrito") else None
        f = fichas.get(cid, {})
        r = regcess.get(cid, {})

        u = {
            "cod_ine": c["cod_ine"],
            "municipio": munis.get(c["cod_ine"]),
            "direccion": c["direccion"],
            "cp": c["cp"],
        }
        if c["cod_ine"] == COD_MADRID:
            u["distrito"] = {"cod": cod_d, "nombre": dists.get(cod_d)} if cod_d else None

        if f.get("lat") and f.get("lon"):
            u["geo"] = {"type": "Point", "coordinates": [float(f["lon"]), float(f["lat"])]}
        elif r.get("geo"):
            u["geo"] = r["geo"]
        return u

    def montar_fuentes(c):
        cid = c.get("hosp_id") or c.get("cep_id")
        lista = [
            {
                "tipo": "ficha_portal",
                "url": f"https://www.comunidad.madrid/centros/{c['slug_centros']}",
                "fecha": c["fecha_consulta"],
            }
        ]
        if c["regcess_id"]:
            lista.append(
                {
                    "tipo": "registro_F01",
                    "regcess_id": c["regcess_id"],
                    "version": regcess.get(cid, {}).get("fecha_version_regcess"),
                }
            )
        return lista

    # Construir colecciones JSON para MongoDB
    centros_docs = []
    for h in hosp:
        oferta = [
            {
                "esp_id": o["esp_id"],
                "especialidad": esp_by_id[o["esp_id"]]["nombre_normalizado"],
                "area": o["area_publicada"],
                "nombre_publicado": o["nombre_publicado"],
                "fuente_url": o["fuente_url"],
                "fecha_consulta": o["fecha_consulta"],
            }
            for o in of_h
            if o["hosp_id"] == h["hosp_id"] and o["esp_id"] in esp_by_id
        ]
        centros_docs.append(
            {
                "_id": h["hosp_id"],
                "tipo": "HOSPITAL",
                "nombre": h["nombre_oficial"],
                "regcess_id": h["regcess_id"] or None,
                "slug": h["slug_centros"],
                "web": f"https://www.comunidad.madrid/hospital/{h['codigo_web']}/" if h["codigo_web"] else None,
                "ubicacion": montar_ubicacion(h),
                "oferta": oferta,
                "fuentes": montar_fuentes(h),
                "estado_verificacion": h["verificado"],
            }
        )

    for c in ceps:
        vh = [
            {
                "hosp_id": v["hosp_id"],
                "tipo": v["tipo_vinculo"],
                "fuente_url": v["fuente_url"],
                "fecha_consulta": v["fecha_consulta"],
            }
            for v in vinc
            if v["cep_id"] == c["cep_id"]
        ]
        oferta = [
            {
                "esp_id": o["esp_id"],
                "especialidad": esp_by_id[o["esp_id"]]["nombre_normalizado"],
                "nombre_publicado": o["nombre_publicado"],
                "tipo_evidencia": o["tipo_evidencia"],
                "fuente_url": o["fuente_url"],
                "fecha_consulta": o["fecha_consulta"],
            }
            for o in of_c
            if o["cep_id"] == c["cep_id"] and o["esp_id"] in esp_by_id
        ]
        centros_docs.append(
            {
                "_id": c["cep_id"],
                "tipo": "CEP",
                "nombre": c["nombre_oficial"],
                "regcess_id": c["regcess_id"] or None,
                "slug": c["slug_centros"],
                "ubicacion": montar_ubicacion(c),
                "hospitales_vinculados": vh,
                "oferta": oferta,
                "fuentes": montar_fuentes(c),
                "estado_verificacion": c["verificado"],
            }
        )

    municipios_docs = []
    for k, v in munis.items():
        doc = {"_id": k, "nombre": v}
        if k == COD_MADRID:
            doc["distritos"] = [{"cod": d, "nombre": n} for d, n in dists.items()]
        municipios_docs.append(doc)

    esp_docs = [
        {
            "_id": e["esp_id"],
            "nombre": e["nombre_normalizado"],
            "sinonimos": [s for s in e["sinonimos"].split("|") if s],
            "area_referencia": e["area_referencia"],
        }
        for e in esps
    ]

    out = PROCESSED / "mongo"
    escribir_json(out / "centros.json", centros_docs)
    escribir_json(out / "municipios.json", municipios_docs)
    escribir_json(out / "especialidades.json", esp_docs)

    # Generar CSV para Neo4j
    escribir_csv(
        NEO4J_IMPORT / "hospitales.csv",
        [
            {"id": d["_id"], "nombre": d["nombre"], "regcess_id": d["regcess_id"] or "", "slug": d["slug"]}
            for d in centros_docs
            if d["tipo"] == "HOSPITAL"
        ],
    )
    escribir_csv(
        NEO4J_IMPORT / "ceps.csv",
        [
            {"id": d["_id"], "nombre": d["nombre"], "regcess_id": d["regcess_id"] or "", "slug": d["slug"]}
            for d in centros_docs
            if d["tipo"] == "CEP"
        ],
    )
    escribir_csv(
        NEO4J_IMPORT / "especialidades.csv",
        [{"id": e["_id"], "nombre": e["nombre"]} for e in esp_docs],
    )
    escribir_csv(
        NEO4J_IMPORT / "municipios.csv",
        [{"cod_ine": k, "nombre": v} for k, v in munis.items()],
    )
    escribir_csv(
        NEO4J_IMPORT / "distritos.csv",
        [{"id": f"{COD_MADRID}-{d}", "cod": d, "nombre": n, "cod_ine": COD_MADRID} for d, n in dists.items()],
    )
    escribir_csv(
        NEO4J_IMPORT / "rel_ubicado.csv",
        [
            {
                "centro_id": d["_id"],
                "cod_ine": d["ubicacion"]["cod_ine"],
                "distrito_id": f"{COD_MADRID}-{d['ubicacion']['distrito']['cod']}"
                if d["ubicacion"].get("distrito")
                else "",
            }
            for d in centros_docs
        ],
    )
    escribir_csv(
        NEO4J_IMPORT / "rel_vinculado.csv",
        vinc,
        ["cep_id", "hosp_id", "tipo_vinculo", "fuente_url", "fecha_consulta"],
    )

    rel_ofrece = []
    for o in of_h:
        rel_ofrece.append(
            {
                "centro_id": o["hosp_id"],
                "esp_id": o["esp_id"],
                "area": o["area_publicada"],
                "tipo_evidencia": "servicio_publicado_hospital",
                "fuente_url": o["fuente_url"],
                "fecha_consulta": o["fecha_consulta"],
            }
        )
    for o in of_c:
        rel_ofrece.append(
            {
                "centro_id": o["cep_id"],
                "esp_id": o["esp_id"],
                "area": "",
                "tipo_evidencia": o["tipo_evidencia"],
                "fuente_url": o["fuente_url"],
                "fecha_consulta": o["fecha_consulta"],
            }
        )
    escribir_csv(NEO4J_IMPORT / "rel_ofrece.csv", rel_ofrece)

    # Resumen por consola
    esp_area = defaultdict(set)
    hosp_por_esp = defaultdict(set)
    areas_hosp = defaultdict(set)
    for o in of_h:
        esp_area[o["esp_id"]].add(o["area_publicada"])
        hosp_por_esp[o["esp_id"]].add(o["hosp_id"])
        areas_hosp[o["hosp_id"]].add(o["area_publicada"])

    esp_usadas = set(esp_area) | {o["esp_id"] for o in of_c}
    hosp_con_cep = {v["hosp_id"] for v in vinc if v["cep_id"] in ids_cep}
    mun_usados = {c["cod_ine"] for c in hosp + ceps}
    n_medicas = sum("medica" in a for a in esp_area.values())
    n_quirurgicas = sum("quirurgica" in a for a in esp_area.values())
    n_en_3_hosp = sum(len(v) >= 3 for v in hosp_por_esp.values())
    hosp_incompletos = [
        h["hosp_id"] for h in hosp if not {"medica", "quirurgica"} <= areas_hosp[h["hosp_id"]]
    ]
    madrid_sin_dist = [
        c["cep_id"] for c in ceps if c["cod_ine"] == COD_MADRID and not c["cod_distrito"]
    ]

    print(f"Generado: {len(centros_docs)} centros ({len(hosp)} hospitales, {len(ceps)} CEPs)")
    print(f"Municipios: {len(mun_usados)} | Especialidades usadas: {len(esp_usadas)} "
          f"(medicas: {n_medicas}, quirurgicas: {n_quirurgicas})")
    print(f"Especialidades en >=3 hospitales: {n_en_3_hosp} | Hospitales con CEP: {len(hosp_con_cep)}")
    if hosp_incompletos:
        print(f"Faltan areas (medica/quirurgica) en: {', '.join(hosp_incompletos)}")
    if madrid_sin_dist:
        print(f"CEPs de Madrid sin distrito: {', '.join(madrid_sin_dist)}")

    if errores:
        print("\nErrores:")
        for e in errores:
            print(f"  - {e}")
    else:
        print("\nErrores: ninguno")

    if avisos:
        print("\nAvisos / discrepancias entre fuentes:")
        for a in avisos:
            print(f"  - {a}")

    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())