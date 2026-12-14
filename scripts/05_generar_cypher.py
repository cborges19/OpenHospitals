"""Genera neo4j/02_carga.cypher con los datos embebidos (UNWIND + MERGE) a partir de neo4j/import/*.csv.
Vale para Neo4j Desktop y Aura y es re-ejecutable sin duplicados.
"""
from __future__ import annotations

import json

from comun import NEO4J_IMPORT, RAIZ, leer_csv


def literal(v) -> str:
    """Literal Cypher: las claves de mapa van sin comillas (JSON no es Cypher válido)."""
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {literal(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[\n  " + ",\n  ".join(literal(x) for x in v) + "\n]"
    return json.dumps(v, ensure_ascii=False)


def lista(nombre: str) -> str:
    return literal(leer_csv(NEO4J_IMPORT / nombre))


BLOQUES = [
    ("Municipios", "municipios.csv",
     "UNWIND $rows AS r MERGE (m:Municipio {cod_ine: r.cod_ine}) SET m.nombre = r.nombre"),
    ("Distritos", "distritos.csv",
     "UNWIND $rows AS r MERGE (d:Distrito {id: r.id}) SET d.cod = r.cod, d.nombre = r.nombre "
     "WITH d, r MATCH (m:Municipio {cod_ine: r.cod_ine}) MERGE (d)-[:PERTENECE_A]->(m)"),
    ("Hospitales", "hospitales.csv",
     "UNWIND $rows AS r MERGE (h:Centro:Hospital {id: r.id}) "
     "SET h.nombre = r.nombre, h.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END, h.slug = r.slug"),
    ("Centros de especialidades", "ceps.csv",
     "UNWIND $rows AS r MERGE (c:Centro:CentroEspecialidades {id: r.id}) "
     "SET c.nombre = r.nombre, c.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END, c.slug = r.slug"),
    ("Especialidades", "especialidades.csv",
     "UNWIND $rows AS r MERGE (e:Especialidad {id: r.id}) SET e.nombre = r.nombre"),
    ("Ubicación en municipio", "rel_ubicado.csv",
     "UNWIND $rows AS r MATCH (c:Centro {id: r.centro_id}) MATCH (m:Municipio {cod_ine: r.cod_ine}) "
     "MERGE (c)-[:UBICADO_EN]->(m)"),
    ("Ubicación en distrito", "rel_ubicado.csv",
     "UNWIND [x IN $rows WHERE x.distrito_id <> ''] AS r MATCH (c:Centro {id: r.centro_id}) "
     "MATCH (d:Distrito {id: r.distrito_id}) MERGE (c)-[:EN_DISTRITO]->(d)"),
    ("Vinculación administrativa CEP -> hospital", "rel_vinculado.csv",
     "UNWIND $rows AS r MATCH (c:CentroEspecialidades {id: r.cep_id}) MATCH (h:Hospital {id: r.hosp_id}) "
     "MERGE (c)-[v:VINCULADO_A]->(h) SET v.tipo = r.tipo_vinculo, v.fuente = r.fuente_url, v.fecha = r.fecha_consulta"),
    ("Oferta asistencial (prestación efectiva)", "rel_ofrece.csv",
     "UNWIND $rows AS r MATCH (c:Centro {id: r.centro_id}) MATCH (e:Especialidad {id: r.esp_id}) "
     "MERGE (c)-[o:OFRECE]->(e) SET o.area = CASE r.area WHEN '' THEN null ELSE r.area END, o.evidencia = r.tipo_evidencia, "
     "o.fuente = r.fuente_url, o.fecha = r.fecha_consulta"),
]


def main():
    partes = ["// Generado por scripts/05_generar_cypher.py. Ejecutar DESPUÉS de 01_restricciones.cypher.",
              "// Cada bloque es idempotente (MERGE): se puede repetir sin crear duplicados.", ""]
    for titulo, fichero, cypher in BLOQUES:
        partes += [f"// --- {titulo} ---", f":param rows => {lista(fichero)};", cypher + ";", ""]
    destino = RAIZ / "neo4j" / "02_carga.cypher"
    destino.write_text("\n".join(partes), encoding="utf-8")
    print(f"[ok] {destino}")


if __name__ == "__main__":
    main()
