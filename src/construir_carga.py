"""Construye los ficheros de carga a partir de los CSV de data/.

    python3 src/construir_carga.py

Entrada (rellenada a mano desde las fuentes, ver data/sources/PROCEDENCIA.md):
    data/hospitales.csv, centros_especialidades.csv, vinculaciones.csv, especialidades.csv,
    oferta_hospital.csv, oferta_cep.csv, municipios.csv, distritos_madrid.csv

Salida (no editar a mano, se regenera):
    carga/mongo/centros.json, municipios.json, especialidades.json
    carga/neo4j/02_carga.cypher          (UNWIND + MERGE)
    carga/informe_validacion.md          (mínimos de la rúbrica y errores)

Antes de generar comprueba IDs duplicados, referencias entre CSV, fuentes y mínimos
de la rúbrica. Si hay errores, no escribe nada y termina con código 1.
Solo usa la biblioteca estándar de Python.
"""
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / "data"
CARGA = RAIZ / "carga"
COD_MADRID = "28079"


# ---------------------------------------------------------------- utilidades

def leer_csv(nombre):
    with open(DATA / nombre, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in fila.items()} for fila in csv.DictReader(f)]


def clave_texto(s):
    """Para detectar duplicados por escritura: minúsculas, sin tildes ni signos."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def escribir_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def a_cypher(valor):
    """Convierte listas/diccionarios de Python a literales Cypher (claves sin comillas).
    Todo en una línea: :param debe ir en una sola línea en cypher-shell."""
    if isinstance(valor, dict):
        return "{" + ", ".join(f"{k}: {a_cypher(v)}" for k, v in valor.items()) + "}"
    if isinstance(valor, list):
        return "[" + ", ".join(a_cypher(x) for x in valor) + "]"
    return json.dumps(valor, ensure_ascii=False)


# ---------------------------------------------------------------- validación

def validar(hosp, ceps, vinc, esps, of_h, of_c, munis, dists):
    errores = []
    ids_hosp = {h["hosp_id"] for h in hosp}
    ids_cep = {c["cep_id"] for c in ceps}
    ids_esp = {e["esp_id"] for e in esps}

    for nombre, filas, campo in [("hospitales", hosp, "hosp_id"),
                                 ("centros_especialidades", ceps, "cep_id"),
                                 ("especialidades", esps, "esp_id")]:
        vistos = set()
        for f in filas:
            if f[campo] in vistos:
                errores.append(f"{nombre}: ID duplicado {f[campo]}")
            vistos.add(f[campo])

    por_nombre = defaultdict(list)
    for e in esps:
        por_nombre[clave_texto(e["nombre_normalizado"])].append(e["esp_id"])
    errores += [f"especialidades duplicadas por escritura: {v}" for v in por_nombre.values() if len(v) > 1]

    for c in hosp + ceps:
        cid = c.get("hosp_id") or c.get("cep_id")
        if c["cod_ine"] not in munis:
            errores.append(f"{cid}: cod_ine {c['cod_ine']} no está en municipios.csv")
        if c["cod_ine"] == COD_MADRID and c["cod_distrito"].zfill(2) not in dists:
            errores.append(f"{cid}: está en Madrid y su cod_distrito '{c['cod_distrito']}' no es válido")

    for v in vinc:
        if v["cep_id"] not in ids_cep:
            errores.append(f"vinculaciones: cep_id desconocido {v['cep_id']}")
        if v["hosp_id"] not in ids_hosp:
            errores.append(f"vinculaciones: hosp_id desconocido {v['hosp_id']}")
        if not v["fuente_url"]:
            errores.append(f"vinculaciones: sin fuente_url {v['cep_id']} -> {v['hosp_id']}")

    for nombre, filas, campo, ids in [("oferta_hospital", of_h, "hosp_id", ids_hosp),
                                      ("oferta_cep", of_c, "cep_id", ids_cep)]:
        pares = set()
        for o in filas:
            if o[campo] not in ids:
                errores.append(f"{nombre}: {campo} desconocido {o[campo]}")
            if o["esp_id"] not in ids_esp:
                errores.append(f"{nombre}: esp_id desconocido {o['esp_id']}")
            if not o["fuente_url"]:
                errores.append(f"{nombre}: sin fuente_url {o[campo]}/{o['esp_id']}")
            if (o[campo], o["esp_id"]) in pares:
                errores.append(f"{nombre}: fila repetida {o[campo]}/{o['esp_id']}")
            pares.add((o[campo], o["esp_id"]))
    for o in of_h:
        if o["area_publicada"] not in ("medica", "quirurgica"):
            errores.append(f"oferta_hospital: área no válida '{o['area_publicada']}' en {o['hosp_id']}/{o['esp_id']}")

    # Mínimos de la rúbrica (Parte A.2)
    areas_esp, hosp_esp, areas_hosp = defaultdict(set), defaultdict(set), defaultdict(set)
    for o in of_h:
        areas_esp[o["esp_id"]].add(o["area_publicada"])
        hosp_esp[o["esp_id"]].add(o["hosp_id"])
        areas_hosp[o["hosp_id"]].add(o["area_publicada"])
    esp_usadas = set(areas_esp) | {o["esp_id"] for o in of_c}
    n_med = sum("medica" in a for a in areas_esp.values())
    n_quir = sum("quirurgica" in a for a in areas_esp.values())
    n_3h = sum(len(h) >= 3 for h in hosp_esp.values())
    hosp_con_cep = {v["hosp_id"] for v in vinc}
    incompletos = [h["hosp_id"] for h in hosp if not {"medica", "quirurgica"} <= areas_hosp[h["hosp_id"]]]
    municipios_usados = {c["cod_ine"] for c in hosp + ceps}

    minimos = [
        ("Hospitales", 6, len(hosp)),
        ("Centros de especialidades", 8, len(ceps)),
        ("Hospitales con algún centro vinculado", 4, len(hosp_con_cep)),
        ("Especialidades distintas con oferta", 10, len(esp_usadas)),
        ("Especialidades del área médica", 4, n_med),
        ("Especialidades del área quirúrgica", 4, n_quir),
        ("Especialidades ofrecidas en 3 o más hospitales", 3, n_3h),
        ("Hospitales con especialidades de las dos áreas", len(hosp), len(hosp) - len(incompletos)),
        ("Municipios", 3, len(municipios_usados)),
    ]
    errores += [f"mínimo de la rúbrica no cumplido: {n} ({v} < {m})" for n, m, v in minimos if v < m]
    return errores, minimos


# ---------------------------------------------------------------- MongoDB

def documentos_mongo(hosp, ceps, vinc, esps, of_h, of_c, munis, dists):
    esp_por_id = {e["esp_id"]: e for e in esps}

    def ubicacion(c):
        u = {"cod_ine": c["cod_ine"], "municipio": munis[c["cod_ine"]],
             "direccion": c["direccion"], "cp": c["cp"]}
        if c["cod_ine"] == COD_MADRID:
            cod = c["cod_distrito"].zfill(2)
            u["distrito"] = {"cod": cod, "nombre": dists[cod]}
        return u

    def fuentes(c):
        lista = [{"tipo": "ficha_comunidad_madrid",
                  "url": f"https://www.comunidad.madrid/centros/{c['slug_centros']}",
                  "fecha": c["fecha_consulta"]}]
        if c["regcess_id"]:
            lista.append({"tipo": "registro_centros_F01", "regcess_id": c["regcess_id"]})
        return lista

    def oferta(filas, campo, cid, con_area):
        out = []
        for o in filas:
            if o[campo] != cid:
                continue
            item = {"esp_id": o["esp_id"], "especialidad": esp_por_id[o["esp_id"]]["nombre_normalizado"]}
            if con_area:
                item["area"] = o["area_publicada"]
            else:
                item["tipo_evidencia"] = o["tipo_evidencia"]
            item.update({"nombre_publicado": o["nombre_publicado"], "fuente_url": o["fuente_url"],
                         "fecha_consulta": o["fecha_consulta"]})
            out.append(item)
        return out

    centros = []
    for h in hosp:
        centros.append({
            "_id": h["hosp_id"], "tipo": "HOSPITAL", "nombre": h["nombre_oficial"],
            "regcess_id": h["regcess_id"] or None, "slug": h["slug_centros"],
            "web": f"https://www.comunidad.madrid/hospital/{h['codigo_web']}/" if h["codigo_web"] else None,
            "ubicacion": ubicacion(h),
            "oferta": oferta(of_h, "hosp_id", h["hosp_id"], con_area=True),
            "fuentes": fuentes(h), "estado_verificacion": h["verificado"],
        })
    for c in ceps:
        centros.append({
            "_id": c["cep_id"], "tipo": "CEP", "nombre": c["nombre_oficial"],
            "regcess_id": c["regcess_id"] or None, "slug": c["slug_centros"],
            "ubicacion": ubicacion(c),
            "hospitales_vinculados": [
                {"hosp_id": v["hosp_id"], "tipo": v["tipo_vinculo"],
                 "fuente_url": v["fuente_url"], "fecha_consulta": v["fecha_consulta"]}
                for v in vinc if v["cep_id"] == c["cep_id"]],
            "oferta": oferta(of_c, "cep_id", c["cep_id"], con_area=False),
            "fuentes": fuentes(c), "estado_verificacion": c["verificado"],
        })

    municipios = []
    for cod, nombre in munis.items():
        doc = {"_id": cod, "nombre": nombre}
        if cod == COD_MADRID:
            doc["distritos"] = [{"cod": d, "nombre": n} for d, n in dists.items()]
        municipios.append(doc)

    especialidades = [{"_id": e["esp_id"], "nombre": e["nombre_normalizado"],
                       "sinonimos": [s for s in e["sinonimos"].split("|") if s],
                       "area_referencia": e["area_referencia"]} for e in esps]
    return centros, municipios, especialidades


# ---------------------------------------------------------------- Neo4j

def bloques_cypher(hosp, ceps, vinc, esps, of_h, of_c, munis, dists):
    """Lista de (título, filas, consulta). Cada consulta se ejecuta con UNWIND $rows AS r.
    La usan 02_carga.cypher (carga a mano) y src/cargar_bd.py (carga con credenciales)."""
    centros = hosp + ceps
    return [
        ("Municipios",
         [{"cod_ine": k, "nombre": v} for k, v in munis.items()],
         "MERGE (m:Municipio {cod_ine: r.cod_ine})\nSET m.nombre = r.nombre;"),
        ("Distritos de Madrid",
         [{"id": f"{COD_MADRID}-{d}", "cod": d, "nombre": n} for d, n in dists.items()],
         "MERGE (d:Distrito {id: r.id})\nSET d.cod = r.cod, d.nombre = r.nombre\n"
         f"WITH d\nMATCH (m:Municipio {{cod_ine: '{COD_MADRID}'}})\nMERGE (d)-[:PERTENECE_A]->(m);"),
        ("Hospitales",
         [{"id": h["hosp_id"], "nombre": h["nombre_oficial"], "regcess_id": h["regcess_id"]} for h in hosp],
         "MERGE (h:Centro:Hospital {id: r.id})\n"
         "SET h.nombre = r.nombre, h.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END;"),
        ("Centros de especialidades",
         [{"id": c["cep_id"], "nombre": c["nombre_oficial"], "regcess_id": c["regcess_id"]} for c in ceps],
         "MERGE (c:Centro:CentroEspecialidades {id: r.id})\n"
         "SET c.nombre = r.nombre, c.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END;"),
        ("Especialidades",
         [{"id": e["esp_id"], "nombre": e["nombre_normalizado"]} for e in esps],
         "MERGE (e:Especialidad {id: r.id})\nSET e.nombre = r.nombre;"),
        ("Ubicación: centro -> municipio",
         [{"centro": c.get("hosp_id") or c.get("cep_id"), "cod_ine": c["cod_ine"]} for c in centros],
         "MATCH (c:Centro {id: r.centro})\nMATCH (m:Municipio {cod_ine: r.cod_ine})\nMERGE (c)-[:UBICADO_EN]->(m);"),
        ("Ubicación: centro -> distrito (solo Madrid)",
         [{"centro": c.get("hosp_id") or c.get("cep_id"), "distrito": f"{COD_MADRID}-{c['cod_distrito'].zfill(2)}"}
          for c in centros if c["cod_ine"] == COD_MADRID],
         "MATCH (c:Centro {id: r.centro})\nMATCH (d:Distrito {id: r.distrito})\nMERGE (c)-[:EN_DISTRITO]->(d);"),
        ("Vinculación administrativa: CEP -> hospital",
         [{"cep": v["cep_id"], "hosp": v["hosp_id"], "tipo": v["tipo_vinculo"],
           "fuente": v["fuente_url"], "fecha": v["fecha_consulta"]} for v in vinc],
         "MATCH (c:CentroEspecialidades {id: r.cep})\nMATCH (h:Hospital {id: r.hosp})\n"
         "MERGE (c)-[v:VINCULADO_A]->(h)\nSET v.tipo = r.tipo, v.fuente = r.fuente, v.fecha = r.fecha;"),
        ("Oferta de los hospitales (con área médica/quirúrgica)",
         [{"centro": o["hosp_id"], "esp": o["esp_id"], "area": o["area_publicada"],
           "fuente": o["fuente_url"], "fecha": o["fecha_consulta"]} for o in of_h],
         "MATCH (c:Hospital {id: r.centro})\nMATCH (e:Especialidad {id: r.esp})\n"
         "MERGE (c)-[o:OFRECE]->(e)\n"
         "SET o.area = r.area, o.evidencia = 'servicio_publicado_hospital', o.fuente = r.fuente, o.fecha = r.fecha;"),
        ("Oferta de los centros de especialidades",
         [{"centro": o["cep_id"], "esp": o["esp_id"], "evidencia": o["tipo_evidencia"],
           "fuente": o["fuente_url"], "fecha": o["fecha_consulta"]} for o in of_c],
         "MATCH (c:CentroEspecialidades {id: r.centro})\nMATCH (e:Especialidad {id: r.esp})\n"
         "MERGE (c)-[o:OFRECE]->(e)\n"
         "SET o.evidencia = r.evidencia, o.fuente = r.fuente, o.fecha = r.fecha;"),
    ]


def cypher_carga(*tablas):
    lineas = ["// GENERADO por src/construir_carga.py a partir de data/*.csv: no editar a mano.",
              "// Ejecutar después de 01_restricciones.cypher. Se puede repetir sin crear duplicados (MERGE).", ""]
    for titulo, filas, consulta in bloques_cypher(*tablas):
        lineas += [f"// {titulo} ({len(filas)})", f":param rows => {a_cypher(filas)};",
                   "UNWIND $rows AS r", consulta, ""]
    return "\n".join(lineas)


# ---------------------------------------------------------------- informe

def informe(minimos, errores, n):
    l = ["# Informe de validación", "",
         "Generado por `src/construir_carga.py` a partir de `data/*.csv`.", "",
         "## Mínimos de la rúbrica (Parte A.2)", "",
         "| Requisito | Mínimo | Tenemos | ¿Cumple? |", "|---|---|---|---|"]
    l += [f"| {nom} | {m} | {v} | {'sí' if v >= m else '**NO**'} |" for nom, m, v in minimos]
    l += ["", "## Errores", ""] + ([f"- {e}" for e in errores] or ["Ninguno."])
    l += ["", "## Registros generados", "",
          f"- MongoDB: {n['centros']} centros, {n['municipios']} municipios, {n['especialidades']} especialidades",
          f"- Neo4j: {n['vinc']} `VINCULADO_A`, {n['of_h']} `OFRECE` de hospitales, {n['of_c']} `OFRECE` de CEP", "",
          "Las discrepancias entre fuentes y las decisiones tomadas a mano están en "
          "`data/sources/PROCEDENCIA.md`.", ""]
    return "\n".join(l)


def leer_tablas():
    hosp = leer_csv("hospitales.csv")
    ceps = leer_csv("centros_especialidades.csv")
    vinc = leer_csv("vinculaciones.csv")
    esps = leer_csv("especialidades.csv")
    of_h = leer_csv("oferta_hospital.csv")
    of_c = leer_csv("oferta_cep.csv")
    munis = {m["cod_ine"]: m["nombre"] for m in leer_csv("municipios.csv")}
    dists = {d["cod_distrito"].zfill(2): d["nombre"] for d in leer_csv("distritos_madrid.csv")}
    return hosp, ceps, vinc, esps, of_h, of_c, munis, dists


def main():
    tablas = leer_tablas()
    vinc, of_h, of_c = tablas[2], tablas[4], tablas[5]
    errores, minimos = validar(*tablas)
    print("Mínimos de la rúbrica:")
    for nom, m, v in minimos:
        print(f"  {'OK ' if v >= m else 'NO '} {nom}: {v} (mínimo {m})")
    if errores:
        print("\nErrores (no se ha generado nada):")
        for e in errores:
            print(f"  - {e}")
        return 1

    centros, municipios, especialidades = documentos_mongo(*tablas)
    escribir_json(CARGA / "mongo" / "centros.json", centros)
    escribir_json(CARGA / "mongo" / "municipios.json", municipios)
    escribir_json(CARGA / "mongo" / "especialidades.json", especialidades)
    (CARGA / "neo4j" / "02_carga.cypher").write_text(cypher_carga(*tablas), encoding="utf-8")
    n = {"centros": len(centros), "municipios": len(municipios), "especialidades": len(especialidades),
         "vinc": len(vinc), "of_h": len(of_h), "of_c": len(of_c)}
    (CARGA / "informe_validacion.md").write_text(informe(minimos, errores, n), encoding="utf-8")

    print(f"\nSin errores. Generado en carga/: {n['centros']} centros, {n['municipios']} municipios, "
          f"{n['especialidades']} especialidades; {n['of_h'] + n['of_c']} OFRECE.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
