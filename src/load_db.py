"""Optional load with credentials: push import_files/ to MongoDB and Neo4j without Compass or Aura.

    python src/load_db.py            # both databases
    python src/load_db.py --mongo    # MongoDB only
    python src/load_db.py --neo4j    # Neo4j only

Does the same as the manual load described in the README:
  - MongoDB: drops and recreates centros, municipios and especialidades from import_files/mongo/*.json.
  - Neo4j: creates the constraints in 01_restricciones.cypher and runs the queries in
    02_carga.cypher, passing the data from data/*.csv as parameters. Running it again does not create duplicates.
At the end it prints the counts, which must match the README.
Needs .env (see .env.example) and pip install -r requirements.txt.
"""
import json
import sys

from prepare_data import check, neo4j_params, read_data
from connection import ROOT, mongo_db, neo4j_driver

LOAD_DIR = ROOT / "import_files"


def load_mongo():
    db = mongo_db()
    print(f"MongoDB ({db.name}):")
    for collection in ("municipios", "especialidades", "centros"):
        docs = json.loads((LOAD_DIR / "mongo" / f"{collection}.json").read_text(encoding="utf-8"))
        db[collection].drop()
        db[collection].insert_many(docs)
        print(f"  {collection}: {db[collection].count_documents({})} documents")


def load_neo4j(data):
    driver, database = neo4j_driver()
    print(f"Neo4j ({database}):")
    with driver.session(database=database) as s:
        for line in (LOAD_DIR / "neo4j" / "01_restricciones.cypher").read_text(encoding="utf-8").splitlines():
            if line.strip().upper().startswith("CREATE CONSTRAINT"):
                s.run(line.strip().rstrip(";")).consume()
        params = neo4j_params(data)
        text = (LOAD_DIR / "neo4j" / "02_carga.cypher").read_text(encoding="utf-8")
        code = "\n".join(line for line in text.splitlines() if not line.strip().startswith("//"))
        for query in code.split(";"):
            if query.strip():
                s.run(query, params).consume()
        for r in s.run("MATCH (n) RETURN labels(n) AS labels, count(*) AS n ORDER BY n DESC"):
            print(f"  {':'.join(r['labels'])}: {r['n']}")
        for r in s.run("MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY n DESC"):
            print(f"  {r['type']}: {r['n']}")
    driver.close()


def main():
    args = set(sys.argv[1:])
    do_mongo = "--neo4j" not in args or "--mongo" in args
    do_neo4j = "--mongo" not in args or "--neo4j" in args
    data = read_data()
    if check(data):
        sys.exit("The CSV files in data/ have errors: run python3 src/prepare_data.py first.")
    if do_mongo:
        load_mongo()
    if do_neo4j:
        load_neo4j(data)


if __name__ == "__main__":
    main()
