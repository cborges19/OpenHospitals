"""
Genera neo4j/02_carga.cypher con los datos de neo4j/import/*.csv usando UNWIND y MERGE.
"""

import json

from comun import NEO4J_IMPORT, RAIZ, leer_csv


def a_cypher(valor):
    # En Cypher las claves de los mapas van sin comillas
    if isinstance(valor, dict):
        pares = [f"{k}: {a_cypher(v)}" for k, v in valor.items()]
        return "{" + ", ".join(pares) + "}"
    if isinstance(valor, list):
        items = [a_cypher(x) for x in valor]
        return "[\n  " + ",\n  ".join(items) + "\n]"
    return json.dumps(valor, ensure_ascii=False)


def cargar_bloque(nombre_csv):
    filas = leer_csv(NEO4J_IMPORT / nombre_csv)
    return f":param rows => {a_cypher(filas)};"


def main():
    bloques = [
        (
            "Municipios",
            "municipios.csv",
            "UNWIND $rows AS r\n"
            "MERGE (m:Municipio {cod_ine: r.cod_ine})\n"
            "SET m.nombre = r.nombre;",
        ),
        (
            "Distritos",
            "distritos.csv",
            "UNWIND $rows AS r\n"
            "MERGE (d:Distrito {id: r.id})\n"
            "SET d.cod = r.cod, d.nombre = r.nombre\n"
            "WITH d, r\n"
            "MATCH (m:Municipio {cod_ine: r.cod_ine})\n"
            "MERGE (d)-[:PERTENECE_A]->(m);",
        ),
        (
            "Hospitales",
            "hospitales.csv",
            "UNWIND $rows AS r\n"
            "MERGE (h:Centro:Hospital {id: r.id})\n"
            "SET h.nombre = r.nombre,\n"
            "    h.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END,\n"
            "    h.slug = r.slug;",
        ),
        (
            "Centros de especialidades",
            "ceps.csv",
            "UNWIND $rows AS r\n"
            "MERGE (c:Centro:CentroEspecialidades {id: r.id})\n"
            "SET c.nombre = r.nombre,\n"
            "    c.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END,\n"
            "    c.slug = r.slug;",
        ),
        (
            "Especialidades",
            "especialidades.csv",
            "UNWIND $rows AS r\n"
            "MERGE (e:Especialidad {id: r.id})\n"
            "SET e.nombre = r.nombre;",
        ),
        (
            "Ubicacion en municipio",
            "rel_ubicado.csv",
            "UNWIND $rows AS r\n"
            "MATCH (c:Centro {id: r.centro_id})\n"
            "MATCH (m:Municipio {cod_ine: r.cod_ine})\n"
            "MERGE (c)-[:UBICADO_EN]->(m);",
        ),
        (
            "Ubicacion en distrito",
            "rel_ubicado.csv",
            "UNWIND [x IN $rows WHERE x.distrito_id <> ''] AS r\n"
            "MATCH (c:Centro {id: r.centro_id})\n"
            "MATCH (d:Distrito {id: r.distrito_id})\n"
            "MERGE (c)-[:EN_DISTRITO]->(d);",
        ),
        (
            "Vinculacion CEP -> hospital",
            "rel_vinculado.csv",
            "UNWIND $rows AS r\n"
            "MATCH (c:CentroEspecialidades {id: r.cep_id})\n"
            "MATCH (h:Hospital {id: r.hosp_id})\n"
            "MERGE (c)-[v:VINCULADO_A]->(h)\n"
            "SET v.tipo = r.tipo_vinculo, v.fuente = r.fuente_url, v.fecha = r.fecha_consulta;",
        ),
        (
            "Oferta asistencial",
            "rel_ofrece.csv",
            "UNWIND $rows AS r\n"
            "MATCH (c:Centro {id: r.centro_id})\n"
            "MATCH (e:Especialidad {id: r.esp_id})\n"
            "MERGE (c)-[o:OFRECE]->(e)\n"
            "SET o.area = CASE r.area WHEN '' THEN null ELSE r.area END,\n"
            "    o.evidencia = r.tipo_evidencia,\n"
            "    o.fuente = r.fuente_url,\n"
            "    o.fecha = r.fecha_consulta;",
        ),
    ]

    lineas = [
        "// Carga de nodos y relaciones (ejecutar despues de 01_restricciones.cypher)",
        "",
    ]
    for titulo, csv_file, query in bloques:
        lineas.append(f"// {titulo}")
        lineas.append(cargar_bloque(csv_file))
        lineas.append(query)
        lineas.append("")

    destino = RAIZ / "neo4j" / "02_carga.cypher"
    destino.write_text("\n".join(lineas), encoding="utf-8")
    print(f"Generado {destino}")


main()