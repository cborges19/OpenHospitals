"""Carga opcional con credenciales: sube carga/ a MongoDB y Neo4j sin abrir Compass ni Aura.

    python src/cargar_bd.py            # las dos bases de datos
    python src/cargar_bd.py --mongo    # solo MongoDB
    python src/cargar_bd.py --neo4j    # solo Neo4j

Hace lo mismo que la carga a mano del README:
  - MongoDB: borra y vuelve a crear centros, municipios y especialidades con los JSON de carga/mongo/.
  - Neo4j: crea las restricciones de 01_restricciones.cypher y ejecuta los mismos bloques
    UNWIND + MERGE que 02_carga.cypher. Repetirla no crea duplicados.
Al final muestra los recuentos, que deben coincidir con los del README.
Necesita .env (ver .env.example) y pip install -r requirements.txt.
"""
import json
import sys

from conexion import RAIZ, mongo_db, neo4j_driver
from construir_carga import bloques_cypher, leer_tablas, validar

CARGA = RAIZ / "carga"


def cargar_mongo():
    db = mongo_db()
    print(f"MongoDB ({db.name}):")
    for col in ("municipios", "especialidades", "centros"):
        docs = json.loads((CARGA / "mongo" / f"{col}.json").read_text(encoding="utf-8"))
        db[col].drop()
        db[col].insert_many(docs)
        print(f"  {col}: {db[col].count_documents({})} documentos")


def cargar_neo4j(tablas):
    driver, bd = neo4j_driver()
    print(f"Neo4j ({bd}):")
    with driver.session(database=bd) as s:
        for linea in (CARGA / "neo4j" / "01_restricciones.cypher").read_text(encoding="utf-8").splitlines():
            if linea.strip().upper().startswith("CREATE CONSTRAINT"):
                s.run(linea.strip().rstrip(";")).consume()
        for titulo, filas, consulta in bloques_cypher(*tablas):
            s.run("UNWIND $rows AS r\n" + consulta.rstrip(";"), rows=filas).consume()
        for r in s.run("MATCH (n) RETURN labels(n) AS e, count(*) AS n ORDER BY n DESC"):
            print(f"  {':'.join(r['e'])}: {r['n']}")
        for r in s.run("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY n DESC"):
            print(f"  {r['t']}: {r['n']}")
    driver.close()


def main():
    args = set(sys.argv[1:])
    hacer_mongo = "--neo4j" not in args or "--mongo" in args
    hacer_neo4j = "--mongo" not in args or "--neo4j" in args
    tablas = leer_tablas()
    errores, _ = validar(*tablas)
    if errores:
        sys.exit("Los CSV de data/ tienen errores: ejecuta antes python3 src/construir_carga.py")
    if hacer_mongo:
        cargar_mongo()
    if hacer_neo4j:
        cargar_neo4j(tablas)


if __name__ == "__main__":
    main()
