"""Combined MongoDB + Neo4j query:

    python src/combined_query.py --demo
    python src/combined_query.py --specialty ESP_CARDIOLOGIA --area medica --district Usera
    python src/combined_query.py --specialty ESP_CARDIOLOGIA --area medica --municipality Getafe

MongoDB selects and describes the matching centres. Neo4j shows their links and finds other
centres with the same offer. Both databases share the same ids.
CEP offers have no area (it is not inherited from the hospital). La Paz areas were assigned
by the group.
"""
import sys

from connection import mongo_db, neo4j_driver

AREAS = ("medica", "quirurgica")
# The three cases documented in the report: specialty, area, municipality, district
DEMO_CASES = [
    ("ESP_DERMATOLOGIA", "quirurgica", "Madrid", None),   # Dermatology changes area by hospital
    ("ESP_CARDIOLOGIA", "medica", None, "Usera"),          # a hospital and its own CEP, same district
    ("ESP_CARDIOLOGIA", "medica", None, "Villaverde"),     # no results: no offer checked for that CEP
]


# ---------------------------------------------------------------- 1. MongoDB: select centres

def mongo_filter(specialty, area, municipality, district):
    # $elemMatch keeps specialty and area inside the same oferta element, so a hospital that
    # offers the specialty in one area and another specialty in the requested area does not match.
    # CEP offer elements have no area field, hence the $exists branch.
    query = {"oferta": {"$elemMatch": {"esp_id": specialty,
                                        "$or": [{"area": area}, {"area": {"$exists": False}}]}}}
    if district:
        query["ubicacion.municipio"] = "Madrid"
        query["ubicacion.distrito.nombre"] = district
    elif municipality:
        query["ubicacion.municipio"] = municipality
    return query


def find_centres(db, specialty, area, municipality, district):
    fields = {"nombre": 1, "tipo": 1, "ubicacion.municipio": 1, "ubicacion.distrito.nombre": 1,
              "ubicacion.direccion": 1, "hospitales_vinculados.hosp_id": 1,
              "oferta": {"$elemMatch": {"esp_id": specialty}}}
    cursor = db.centros.find(mongo_filter(specialty, area, municipality, district), fields)
    return list(cursor.sort([("tipo", -1), ("nombre", 1)]))  # hospitals first, then CEPs


# ---------------------------------------------------------------- 2. Neo4j: relations and other centres

RELATIONS_QUERY = """
MATCH (c:Centro)-[o:OFRECE]->(e:Especialidad {id: $specialty})
WHERE c.id IN $ids
OPTIONAL MATCH (c)-[:VINCULADO_A]->(h:Hospital)
OPTIONAL MATCH (c)<-[:VINCULADO_A]-(cep:CentroEspecialidades)
OPTIONAL MATCH (c)-[:UBICADO_EN]->(m:Municipio)
OPTIONAL MATCH (c)-[:EN_DISTRITO]->(d:Distrito)
RETURN c.id AS id, c.nombre AS centre, labels(c) AS labels, e.nombre AS specialty, o.area AS area,
       collect(DISTINCT h.nombre) AS linked_hospitals, collect(DISTINCT cep.nombre) AS linked_centres,
       m.nombre AS municipality, d.nombre AS district
ORDER BY centre
"""

OTHER_CENTRES_QUERY = """
MATCH (c:Centro)-[o:OFRECE]->(e:Especialidad {id: $specialty})
WHERE NOT c.id IN $ids AND (o.area IS NULL OR o.area = $area)
OPTIONAL MATCH (c)-[:VINCULADO_A]->(h:Hospital)
OPTIONAL MATCH (c)<-[:VINCULADO_A]-(cep:CentroEspecialidades)
OPTIONAL MATCH (c)-[:UBICADO_EN]->(m:Municipio)
OPTIONAL MATCH (c)-[:EN_DISTRITO]->(d:Distrito)
RETURN c.id AS id, c.nombre AS centre, labels(c) AS labels, e.nombre AS specialty, o.area AS area,
       collect(DISTINCT h.nombre) AS linked_hospitals, collect(DISTINCT cep.nombre) AS linked_centres,
       m.nombre AS municipality, d.nombre AS district
ORDER BY municipality, centre
"""


def neo4j_relations(driver, database, specialty, area, ids):
    params = {"specialty": specialty, "area": area, "ids": ids}
    with driver.session(database=database) as s:
        found = [dict(r) for r in s.run(RELATIONS_QUERY, params)]
        others = [dict(r) for r in s.run(OTHER_CENTRES_QUERY, params)]
    return found, others



def centre_type(labels):
    return "Hospital" if "Hospital" in labels else "Centro de especialidades"


def link(row):
    if "Hospital" not in row["labels"]:
        return "linked to " + (", ".join(row["linked_hospitals"]) or "no hospital in the catalogue")
    if row["linked_centres"]:
        # administrative link only: these centres do not necessarily offer the specialty
        return "administratively linked centres: " + ", ".join(sorted(row["linked_centres"]))
    return "no linked centres in the catalogue"


def print_row(row):
    where = row.get("municipality") or "-"
    if row.get("district"):
        where += ", district " + row["district"]
    print(f"  {row['centre']} ({centre_type(row['labels'])}, {where})"
          f" | OFRECE {row['specialty']} | area: {row.get('area') or 'not published'} | {link(row)}")


def print_results(specialty, area, municipality, district, mongo, neo4j, others):
    place = district or municipality or "the whole Comunidad de Madrid"
    print(f"\n=== {specialty} | area {area} | {place} ===")
    print(f"MongoDB: {len(mongo)} centre(s) with the specialty recorded")
    for doc in mongo:
        offer = (doc.get("oferta") or [{}])[0]
        location = doc.get("ubicacion") or {}
        where = (location.get("distrito") or {}).get("nombre") or location.get("municipio")
        print(f"  {doc['nombre']} ({doc['tipo']}, {where}) | {offer.get('especialidad', specialty)}"
              f" | area: {offer.get('area', 'not published')}")
    if not mongo:
        print("  No results in the catalogue for that place. It does not mean the service does not")
        print("  exist: it may not be published, or could not be checked for that centre.")
    print("Neo4j: relations of the centres found")
    for row in neo4j:
        print_row(row)
    print(f"Neo4j: {len(others)} other centre(s) with the same offer outside the place")
    for row in others:
        print_row(row)




def check_values(db, specialty, municipality, district):
    # A typo must not look like "nobody offers it"
    if not db.especialidades.find_one({"_id": specialty}):
        sys.exit(f"Unknown specialty {specialty}. Use an id from data/especialidades.csv.")
    if municipality and not db.municipios.find_one({"nombre": municipality}):
        sys.exit(f"Unknown municipality {municipality}. Use a name from data/municipios.csv.")
    if district and not db.municipios.find_one({"distritos.nombre": district}):
        sys.exit(f"Unknown district {district}. Use a name from data/distritos_madrid.csv.")


def run(db, driver, database, specialty, area, municipality=None, district=None):
    check_values(db, specialty, municipality, district)
    mongo = find_centres(db, specialty, area, municipality, district)
    ids = [doc["_id"] for doc in mongo]
    neo4j, others = neo4j_relations(driver, database, specialty, area, ids)
    print_results(specialty, area, municipality, district, mongo, neo4j, others)
    return mongo, neo4j, others


def parse_args(argv):
    # Same manual parsing as load_db.py: --demo, or --specialty/--area and one place
    args = {"specialty": None, "area": None, "municipality": None, "district": None, "demo": False}
    it = iter(argv)
    for arg in it:
        if arg == "--demo":
            args["demo"] = True
        elif arg in ("--specialty", "--area", "--municipality", "--district"):
            args[arg[2:]] = next(it, None)
            if args[arg[2:]] is None:
                sys.exit(f"Missing value after {arg}.")
        else:
            sys.exit(f"Unknown argument {arg}. See the examples at the top of this file.")
    if not args["demo"]:
        if not args["specialty"] or args["area"] not in AREAS:
            sys.exit("Give --specialty and --area medica|quirurgica (or --demo). "
                     "See the examples at the top of this file.")
        if args["municipality"] and args["district"]:
            sys.exit("Give a municipality or a district, not both.")
    return args


def main():
    args = parse_args(sys.argv[1:])
    db = mongo_db()
    driver, database = neo4j_driver()
    try:
        if args["demo"]:
            for specialty, area, municipality, district in DEMO_CASES:
                run(db, driver, database, specialty, area, municipality, district)
        else:
            run(db, driver, database, args["specialty"], args["area"],
                args["municipality"], args["district"])
    finally:
        driver.close()


if __name__ == "__main__":
    main()