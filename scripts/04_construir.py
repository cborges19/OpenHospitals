"""Construye los ficheros finales para MongoDB y Neo4j a partir de manual/ (fuente de verdad),
los enriquece con data/interim/ y valida los mínimos de la rúbrica y las discrepancias entre fuentes.
Salidas: data/processed/mongo/*.json, neo4j/import/*.csv, data/processed/informe_validacion.md
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict

from comun import (INTERIM, MANUAL, NEO4J_IMPORT, PROCESSED, clave_texto, escribir_csv,
                   escribir_json, leer_csv)

MADRID = "28079"


def cargar_json(ruta, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def main() -> int:
    hosp = leer_csv(MANUAL / "hospitales.csv")
    ceps = leer_csv(MANUAL / "centros_especialidades.csv")
    vinc = leer_csv(MANUAL / "vinculaciones.csv")
    esps = leer_csv(MANUAL / "especialidades.csv")
    of_h = leer_csv(MANUAL / "oferta_hospital.csv")
    of_c = leer_csv(MANUAL / "oferta_cep.csv")
    munis = {m["cod_ine"]: m["nombre"] for m in leer_csv(MANUAL / "municipios.csv")}
    dists = {d["cod_distrito"].zfill(2): d["nombre"] for d in leer_csv(MANUAL / "distritos_madrid.csv")}
    esp_by_id = {e["esp_id"]: e for e in esps}

    regcess = {c["id_practica"]: c for c in cargar_json(INTERIM / "regcess_centros.json", [])}
    fichas = {f["id_practica"]: f for f in cargar_json(INTERIM / "fichas_comunidad.json", [])}

    errores, avisos = [], []
    ids_hosp = {h["hosp_id"] for h in hosp}
    ids_cep = {c["cep_id"] for c in ceps}

    # ---------- integridad referencial y duplicados ----------
    for nombre, filas, campo in [("hospitales", hosp, "hosp_id"), ("centros", ceps, "cep_id"),
                                 ("especialidades", esps, "esp_id")]:
        vistos = set()
        for f in filas:
            if f[campo] in vistos:
                errores.append(f"ID duplicado en {nombre}: {f[campo]}")
            vistos.add(f[campo])
    claves_nombre = defaultdict(list)
    for e in esps:
        claves_nombre[clave_texto(e["nombre_normalizado"])].append(e["esp_id"])
    for k, v in claves_nombre.items():
        if len(v) > 1:
            errores.append(f"Especialidades duplicadas por escritura: {v}")
    for v in vinc:
        if v["cep_id"] not in ids_cep: errores.append(f"vinculaciones: cep_id desconocido {v['cep_id']}")
        if v["hosp_id"] not in ids_hosp: errores.append(f"vinculaciones: hosp_id desconocido {v['hosp_id']}")
        if not v["fuente_url"]: errores.append(f"vinculación sin fuente: {v['cep_id']}->{v['hosp_id']}")
    pares = set()
    for o in of_h:
        if o["hosp_id"] not in ids_hosp: errores.append(f"oferta_hospital: hosp_id desconocido {o['hosp_id']}")
        if o["esp_id"] not in esp_by_id: errores.append(f"oferta_hospital: esp_id desconocido {o['esp_id']}")
        if o["area_publicada"] not in ("medica", "quirurgica"): errores.append(f"área no válida: {o}")
        if not o["fuente_url"]: errores.append(f"oferta sin fuente: {o['hosp_id']}/{o['esp_id']}")
        if (o["hosp_id"], o["esp_id"]) in pares: errores.append(f"oferta duplicada {o['hosp_id']}/{o['esp_id']}")
        pares.add((o["hosp_id"], o["esp_id"]))
    for o in of_c:
        if o["cep_id"] not in ids_cep: errores.append(f"oferta_cep: cep_id desconocido {o['cep_id']}")
        if o["esp_id"] not in esp_by_id: errores.append(f"oferta_cep: esp_id desconocido {o['esp_id']}")
        if not o["fuente_url"]: errores.append(f"oferta_cep sin fuente: {o['cep_id']}/{o['esp_id']}")
    for c in hosp + ceps:
        if c["cod_ine"] not in munis: errores.append(f"{c.get('hosp_id') or c.get('cep_id')}: cod_ine {c['cod_ine']} no está en municipios.csv")

    # ---------- discrepancias entre fuentes (no bloquean: se documentan) ----------
    for c in hosp + ceps:
        cid = c.get("hosp_id") or c.get("cep_id")
        f, r = fichas.get(cid), regcess.get(cid)
        if f and c.get("cod_distrito") and f.get("distrito") and clave_texto(dists.get(c["cod_distrito"].zfill(2), "")) != clave_texto(f["distrito"]):
            avisos.append(f"{cid}: distrito manual '{dists.get(c['cod_distrito'].zfill(2))}' ≠ portal '{f['distrito']}'")
        if r and f and r.get("cp") and f.get("cp") and str(r["cp"]) != str(f["cp"]):
            avisos.append(f"{cid}: CP registro F01 {r['cp']} ≠ portal {f['cp']}")
        if not c["regcess_id"]:
            avisos.append(f"{cid}: sin nº de registro en F01 (documentar en la memoria)")
        if r and r["dependencia_funcional"] != "Servicios o Institutos de Salud de las CC.AA":
            avisos.append(f"{cid}: F01 indica dependencia '{r['dependencia_funcional']}'")
    vinc_portal = leer_csv(INTERIM / "vinculaciones_portal.csv") if (INTERIM / "vinculaciones_portal.csv").exists() else []
    slug_cep = {c["slug_centros"]: c["cep_id"] for c in ceps}
    portal_pairs = {(slug_cep.get(v["slug_dependiente"]), v["hosp_id"]) for v in vinc_portal}
    for v in vinc:
        if vinc_portal and (v["cep_id"], v["hosp_id"]) not in portal_pairs:
            avisos.append(f"Vinculación {v['cep_id']}->{v['hosp_id']} no aparece en la ficha del hospital descargada")

    # ---------- documentos MongoDB ----------
    def ubicacion(c):
        cod_d = c.get("cod_distrito", "").zfill(2) if c.get("cod_distrito") else None
        f = fichas.get(c.get("hosp_id") or c.get("cep_id"), {})
        r = regcess.get(c.get("hosp_id") or c.get("cep_id"), {})
        u = {"cod_ine": c["cod_ine"], "municipio": munis.get(c["cod_ine"]), "direccion": c["direccion"], "cp": c["cp"]}
        if c["cod_ine"] == MADRID:
            u["distrito"] = {"cod": cod_d, "nombre": dists.get(cod_d)} if cod_d else None
        if f.get("lat") and f.get("lon"):
            u["geo"] = {"type": "Point", "coordinates": [float(f["lon"]), float(f["lat"])]}
        elif r.get("geo"):
            u["geo"] = r["geo"]
        return u

    def fuentes(c, extra):
        fu = [{"tipo": "ficha_portal", "url": f"https://www.comunidad.madrid/centros/{c['slug_centros']}", "fecha": c["fecha_consulta"]}]
        if c["regcess_id"]:
            fu.append({"tipo": "registro_F01", "regcess_id": c["regcess_id"],
                       "version": regcess.get(c.get("hosp_id") or c.get("cep_id"), {}).get("fecha_version_regcess")})
        return fu + extra

    centros_docs = []
    for h in hosp:
        oferta = [{"esp_id": o["esp_id"], "especialidad": esp_by_id[o["esp_id"]]["nombre_normalizado"],
                   "area": o["area_publicada"], "nombre_publicado": o["nombre_publicado"],
                   "fuente_url": o["fuente_url"], "fecha_consulta": o["fecha_consulta"]}
                  for o in of_h if o["hosp_id"] == h["hosp_id"] and o["esp_id"] in esp_by_id]
        centros_docs.append({"_id": h["hosp_id"], "tipo": "HOSPITAL", "nombre": h["nombre_oficial"],
                             "regcess_id": h["regcess_id"] or None, "slug": h["slug_centros"],
                             "web": f"https://www.comunidad.madrid/hospital/{h['codigo_web']}/" if h["codigo_web"] else None,
                             "ubicacion": ubicacion(h), "oferta": oferta, "fuentes": fuentes(h, []),
                             "estado_verificacion": h["verificado"]})
    for c in ceps:
        vh = [{"hosp_id": v["hosp_id"], "tipo": v["tipo_vinculo"], "fuente_url": v["fuente_url"],
               "fecha_consulta": v["fecha_consulta"]} for v in vinc if v["cep_id"] == c["cep_id"]]
        oferta = [{"esp_id": o["esp_id"], "especialidad": esp_by_id[o["esp_id"]]["nombre_normalizado"],
                   "nombre_publicado": o["nombre_publicado"], "tipo_evidencia": o["tipo_evidencia"],
                   "fuente_url": o["fuente_url"], "fecha_consulta": o["fecha_consulta"]}
                  for o in of_c if o["cep_id"] == c["cep_id"] and o["esp_id"] in esp_by_id]
        centros_docs.append({"_id": c["cep_id"], "tipo": "CEP", "nombre": c["nombre_oficial"],
                             "regcess_id": c["regcess_id"] or None, "slug": c["slug_centros"],
                             "ubicacion": ubicacion(c), "hospitales_vinculados": vh, "oferta": oferta,
                             "fuentes": fuentes(c, []), "estado_verificacion": c["verificado"]})

    municipios_docs = [{"_id": k, "nombre": v, **({"distritos": [{"cod": d, "nombre": n} for d, n in dists.items()]} if k == MADRID else {})}
                       for k, v in munis.items()]
    esp_docs = [{"_id": e["esp_id"], "nombre": e["nombre_normalizado"],
                 "sinonimos": [s for s in e["sinonimos"].split("|") if s], "area_referencia": e["area_referencia"]} for e in esps]

    out = PROCESSED / "mongo"
    escribir_json(out / "centros.json", centros_docs)
    escribir_json(out / "municipios.json", municipios_docs)
    escribir_json(out / "especialidades.json", esp_docs)

    # ---------- CSV Neo4j ----------
    escribir_csv(NEO4J_IMPORT / "hospitales.csv", [{"id": d["_id"], "nombre": d["nombre"], "regcess_id": d["regcess_id"] or "", "slug": d["slug"]} for d in centros_docs if d["tipo"] == "HOSPITAL"])
    escribir_csv(NEO4J_IMPORT / "ceps.csv", [{"id": d["_id"], "nombre": d["nombre"], "regcess_id": d["regcess_id"] or "", "slug": d["slug"]} for d in centros_docs if d["tipo"] == "CEP"])
    escribir_csv(NEO4J_IMPORT / "especialidades.csv", [{"id": e["_id"], "nombre": e["nombre"]} for e in esp_docs])
    escribir_csv(NEO4J_IMPORT / "municipios.csv", [{"cod_ine": k, "nombre": v} for k, v in munis.items()])
    escribir_csv(NEO4J_IMPORT / "distritos.csv", [{"id": f"{MADRID}-{d}", "cod": d, "nombre": n, "cod_ine": MADRID} for d, n in dists.items()])
    escribir_csv(NEO4J_IMPORT / "rel_ubicado.csv", [{"centro_id": d["_id"], "cod_ine": d["ubicacion"]["cod_ine"],
                                                     "distrito_id": f"{MADRID}-{d['ubicacion']['distrito']['cod']}" if d["ubicacion"].get("distrito") else ""} for d in centros_docs])
    escribir_csv(NEO4J_IMPORT / "rel_vinculado.csv", vinc, ["cep_id", "hosp_id", "tipo_vinculo", "fuente_url", "fecha_consulta"])
    escribir_csv(NEO4J_IMPORT / "rel_ofrece.csv",
                 [{"centro_id": o["hosp_id"], "esp_id": o["esp_id"], "area": o["area_publicada"], "tipo_evidencia": "servicio_publicado_hospital", "fuente_url": o["fuente_url"], "fecha_consulta": o["fecha_consulta"]} for o in of_h] +
                 [{"centro_id": o["cep_id"], "esp_id": o["esp_id"], "area": "", "tipo_evidencia": o["tipo_evidencia"], "fuente_url": o["fuente_url"], "fecha_consulta": o["fecha_consulta"]} for o in of_c])

    # ---------- mínimos de la rúbrica ----------
    esp_area = defaultdict(set); hosp_por_esp = defaultdict(set); areas_hosp = defaultdict(set)
    for o in of_h:
        esp_area[o["esp_id"]].add(o["area_publicada"]); hosp_por_esp[o["esp_id"]].add(o["hosp_id"]); areas_hosp[o["hosp_id"]].add(o["area_publicada"])
    esp_usadas = set(esp_area) | {o["esp_id"] for o in of_c}
    hosp_con_cep = {v["hosp_id"] for v in vinc if v["cep_id"] in ids_cep}
    mun_usados = {c["cod_ine"] for c in hosp + ceps}
    madrid_sin_distrito = [c["cep_id"] for c in ceps if c["cod_ine"] == MADRID and not c["cod_distrito"]] + \
                          [h["hosp_id"] for h in hosp if h["cod_ine"] == MADRID and not h.get("cod_distrito")]
    checks = [
        ("≥ 6 hospitales", len(hosp) >= 6, len(hosp)),
        ("≥ 8 centros de especialidades", len(ceps) >= 8, len(ceps)),
        ("Todos los CEP con ≥1 hospital vinculado", all(any(v["cep_id"] == c["cep_id"] for v in vinc) for c in ceps), ""),
        ("CEP vinculados a ≥ 4 hospitales distintos", len(hosp_con_cep) >= 4, len(hosp_con_cep)),
        ("≥ 10 especialidades distintas", len(esp_usadas) >= 10, len(esp_usadas)),
        ("≥ 4 especialidades área médica", sum("medica" in a for a in esp_area.values()) >= 4, sum("medica" in a for a in esp_area.values())),
        ("≥ 4 especialidades área quirúrgica", sum("quirurgica" in a for a in esp_area.values()) >= 4, sum("quirurgica" in a for a in esp_area.values())),
        ("≥ 3 especialidades en ≥ 3 hospitales", sum(len(v) >= 3 for v in hosp_por_esp.values()) >= 3, sum(len(v) >= 3 for v in hosp_por_esp.values())),
        ("Cada hospital con ≥1 médica y ≥1 quirúrgica", all({"medica", "quirurgica"} <= areas_hosp[h["hosp_id"]] for h in hosp),
         ", ".join(h["hosp_id"] for h in hosp if not {"medica", "quirurgica"} <= areas_hosp[h["hosp_id"]]) or "ok"),
        ("≥ 3 municipios", len(mun_usados) >= 3, len(mun_usados)),
        ("Centros CEP de Madrid con distrito", not [c for c in ceps if c["cod_ine"] == MADRID and not c["cod_distrito"]], ", ".join(madrid_sin_distrito) or "ok"),
    ]
    lineas = ["# Informe de validación\n", "| Requisito | Cumple | Valor |", "|---|---|---|"]
    lineas += [f"| {n} | {'✅' if ok else '❌'} | {v} |" for n, ok, v in checks]
    lineas += ["\n## Errores (bloquean la carga)"] + [f"- {e}" for e in errores or ["ninguno"]]
    lineas += ["\n## Discrepancias / avisos (documentar en la memoria)"] + [f"- {a}" for a in avisos or ["ninguno"]]
    (PROCESSED / "informe_validacion.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
