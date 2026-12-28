"""Combined query: MongoDB selects the centres, Neo4j shows their links and other centres.

    python src/combined_query.py --demo
    python src/combined_query.py --specialty ESP_CARDIOLOGIA --area medica --district Usera
    python src/combined_query.py --specialty ESP_CARDIOLOGIA --area medica --municipality Getafe
"""
import sys

from connection import mongo_db, neo4j_driver

AREAS = ("medica", "quirurgica")
# Specialty, area, municipality, district
DEMO_CASES = [
    ("ESP_DERMATOLOGIA", "quirurgica", "Madrid", None),   # area changes by hospital
    ("ESP_CARDIOLOGIA", "medica", None, "Usera"),          # a hospital and its own CEP
    ("ESP_CARDIOLOGIA", "medica", None, "Villaverde"),     # no results
]


def mongo_filter(specialty, area, include_ceps, municipality, district):
    """MongoDB filter for a specialty and area, with an optional municipality or district."""
    # $elemMatch makes specialty and area match in the same offer; CEP offers have no area
    areas = [{"area": area}]
    if include_ceps:
        areas.append({"area": {"$exists": False}})
    query = {"oferta": {"$elemMatch": {"esp_id": specialty, "$or": areas}}}
    if district:
        query["ubicacion.municipio"] = "Madrid"
        query["ubicacion.distrito.nombre"] = district
    elif municipality:
        query["ubicacion.municipio"] = municipality
    return query


def find_centres(db, specialty, area, include_ceps, municipality, district):
    """Centres that match the search, with only the requested specialty in their offer."""
    fields = {"nombre": 1, "tipo": 1, "ubicacion.municipio": 1, "ubicacion.distrito.nombre": 1,
              "ubicacion.direccion": 1,
              "oferta": {"$elemMatch": {"esp_id": specialty}}}
    cursor = db.centros.find(mongo_filter(specialty, area, include_ceps, municipality, district), fields)
    return list(cursor.sort([("tipo", -1), ("nombre", 1)]))  # hospitals first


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
WHERE NOT c.id IN $ids AND (o.area = $area OR (o.area IS NULL AND $include_ceps))
OPTIONAL MATCH (c)-[:VINCULADO_A]->(h:Hospital)
OPTIONAL MATCH (c)<-[:VINCULADO_A]-(cep:CentroEspecialidades)
OPTIONAL MATCH (c)-[:UBICADO_EN]->(m:Municipio)
OPTIONAL MATCH (c)-[:EN_DISTRITO]->(d:Distrito)
RETURN c.id AS id, c.nombre AS centre, labels(c) AS labels, e.nombre AS specialty, o.area AS area,
       collect(DISTINCT h.nombre) AS linked_hospitals, collect(DISTINCT cep.nombre) AS linked_centres,
       m.nombre AS municipality, d.nombre AS district
ORDER BY municipality, centre
"""


def neo4j_relations(driver, database, specialty, area, include_ceps, ids):
    """Links of the centres found, and other centres with the same offer."""
    params = {"specialty": specialty, "area": area, "include_ceps": include_ceps, "ids": ids}
    with driver.session(database=database) as s:
        found = [dict(r) for r in s.run(RELATIONS_QUERY, params)]
        others = [dict(r) for r in s.run(OTHER_CENTRES_QUERY, params)]
    return found, others


def centre_type(labels):
    """Type of centre according to its Neo4j labels."""
    return "Hospital" if "Hospital" in labels else "Centro de especialidades"


def link(row):
    """Text with the administrative links of a centre."""
    if "Hospital" not in row["labels"]:
        return "linked to " + (", ".join(row["linked_hospitals"]) or "no hospital in the catalogue")
    if row["linked_centres"]:
        # Linked centres do not necessarily offer the specialty
        return "administratively linked centres: " + ", ".join(sorted(row["linked_centres"]))
    return "no linked centres in the catalogue"


def print_row(row):
    """Print one Neo4j result on one line."""
    where = row.get("municipality") or "-"
    if row.get("district"):
        where += ", district " + row["district"]
    print(f"  {row['centre']} ({centre_type(row['labels'])}, {where})"
          f" | OFRECE {row['specialty']} | area: {row.get('area') or 'not published'} | {link(row)}")


def print_results(specialty, area, municipality, district, mongo, neo4j, others):
    """Print the centres from MongoDB, their links and the other centres."""
    place = district or municipality or "the whole Comunidad de Madrid"
    print(f"\n=== {specialty} | area {area} | {place} ===")
    print(f"MongoDB: {len(mongo)} centre(s) with the specialty recorded")
    for doc in mongo:
        offer = (doc.get("oferta") or [{}])[0]
        location = doc.get("ubicacion") or {}
        where = (location.get("distrito") or {}).get("nombre") or location.get("municipio")
        print(f"  {doc['nombre']} ({doc['tipo']}, {where}) | {location.get('direccion', 'no address')} | {offer.get('especialidad', specialty)}"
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
    """Stop if the specialty or place does not exist; otherwise return the specialty."""
    # A typo must not look like an empty result
    found = db.especialidades.find_one({"_id": specialty})
    if not found:
        sys.exit(f"Unknown specialty {specialty}. Use an id from data/especialidades.csv.")
    if municipality and not db.municipios.find_one({"nombre": municipality}):
        sys.exit(f"Unknown municipality {municipality}. Use a name from data/municipios.csv.")
    if district and not db.municipios.find_one({"distritos.nombre": district}):
        sys.exit(f"Unknown district {district}. Use a name from data/distritos_madrid.csv.")
    return found


def ceps_match_area(specialty_doc, area):
    """Whether CEPs are included in a search for this area."""
    # CEPs publish no area, so the reference area of the specialty is used
    return specialty_doc.get("area_referencia") in (area, "variable")


def run(db, driver, database, specialty, area, municipality=None, district=None):
    """Run one search in both databases, joined by the ids of the centres, and print it."""
    specialty_doc = check_values(db, specialty, municipality, district)
    include_ceps = ceps_match_area(specialty_doc, area)
    mongo = find_centres(db, specialty, area, include_ceps, municipality, district)
    ids = [doc["_id"] for doc in mongo]
    neo4j, others = neo4j_relations(driver, database, specialty, area, include_ceps, ids)
    print_results(specialty, area, municipality, district, mongo, neo4j, others)
    return mongo, neo4j, others


def parse_args(argv):
    """Read and check the command line arguments."""
    # --demo alone, or a specialty and area with an optional place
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
    if args["demo"]:
        if len(argv) > 1:
            sys.exit("--demo runs fixed cases and takes no other arguments.")
    else:
        if not args["specialty"] or args["area"] not in AREAS:
            sys.exit("Give --specialty and --area medica|quirurgica (or --demo). "
                     "See the examples at the top of this file.")
        if args["municipality"] and args["district"]:
            sys.exit("Give a municipality or a district, not both.")
    return args


def main():
    """Connect to both databases and run the demo cases or a single search."""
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
