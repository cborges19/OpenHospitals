"""Prepare the load files from the CSV files in data/.

    python3 src/prepare_data.py

1. Read the 8 CSV files in data/ (filled in by hand, see data/sources/sources.md).
2. Check them: duplicate IDs, references between files, specialties written twice,
   repeated offer rows, areas other than medical/surgical and missing sources. If there is an error, nothing is written.
3. Print a summary of counts and write the load files (do not edit them by hand):
     import_files/mongo/centros.json, municipios.json, especialidades.json
     import_files/neo4j/parametros.cypher  (data for the hand-written 02_carga.cypher)

It does not connect to any database: src/load_db.py does the load. Standard library only.
Code is in English; the data (columns, MongoDB fields, Neo4j labels) stays in Spanish.
"""
import csv
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
LOAD_DIR = ROOT / "import_files"
MADRID = "28079"  # INE code of the city of Madrid, the only municipality with districts


# ---------------------------------------------------------------- 1. read

def read_csv(name):
    with open(DATA_DIR / name, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def read_data():
    d = {
        "hospitals": read_csv("hospitales.csv"),
        "ceps": read_csv("centros_especialidades.csv"),
        "links": read_csv("vinculaciones.csv"),
        "specialties": read_csv("especialidades.csv"),
        "hospital_offer": read_csv("oferta_hospital.csv"),
        "cep_offer": read_csv("oferta_cep.csv"),
        "municipalities": {m["cod_ine"]: m["nombre"] for m in read_csv("municipios.csv")},
        "districts": {x["cod_distrito"].zfill(2): x["nombre"] for x in read_csv("distritos_madrid.csv")},
    }
    # Common "id" field for hospitals and CEPs, and two-digit district code
    for h in d["hospitals"]:
        h["id"] = h["hosp_id"]
    for c in d["ceps"]:
        c["id"] = c["cep_id"]
    for c in d["hospitals"] + d["ceps"]:
        c["cod_distrito"] = c["cod_distrito"].zfill(2) if c["cod_distrito"] else ""
    return d


# ---------------------------------------------------------------- 2. check

def plain(text):
    """Lower case without accents, to find a specialty written twice."""
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in text if ch.isalnum())


def check(d):
    """Return the list of errors (empty if the data is consistent)."""
    errors = []
    hosp_ids = [h["id"] for h in d["hospitals"]]
    cep_ids = [c["id"] for c in d["ceps"]]
    spec_ids = [e["esp_id"] for e in d["specialties"]]
    names = [plain(e["nombre_normalizado"]) for e in d["specialties"]]

    for ids in (hosp_ids, cep_ids, spec_ids):
        errors += [f"duplicate ID {i}" for i in set(ids) if ids.count(i) > 1]
    errors += [f"specialty written twice: {n}" for n in set(names) if names.count(n) > 1]

    for c in d["hospitals"] + d["ceps"]:
        if c["cod_ine"] not in d["municipalities"]:
            errors.append(f"{c['id']}: unknown municipality {c['cod_ine']}")
        if c["cod_ine"] == MADRID and c["cod_distrito"] not in d["districts"]:
            errors.append(f"{c['id']}: in Madrid without a valid district")

    for v in d["links"]:
        if v["cep_id"] not in cep_ids or v["hosp_id"] not in hosp_ids:
            errors.append(f"vinculaciones: unknown centre {v['cep_id']} -> {v['hosp_id']}")
    for o in d["hospital_offer"]:
        if o["hosp_id"] not in hosp_ids or o["esp_id"] not in spec_ids:
            errors.append(f"oferta_hospital: unknown ID {o['hosp_id']}/{o['esp_id']}")
    for o in d["cep_offer"]:
        if o["cep_id"] not in cep_ids or o["esp_id"] not in spec_ids:
            errors.append(f"oferta_cep: unknown ID {o['cep_id']}/{o['esp_id']}")

    for name, rows, field in (("oferta_hospital", d["hospital_offer"], "hosp_id"),
                              ("oferta_cep", d["cep_offer"], "cep_id")):
        pairs = [(o[field], o["esp_id"]) for o in rows]
        errors += [f"{name}: repeated row {p}" for p in set(pairs) if pairs.count(p) > 1]
    for o in d["hospital_offer"]:
        if o["area_publicada"] not in ("medica", "quirurgica"):
            errors.append(f"oferta_hospital: invalid area '{o['area_publicada']}' in {o['hosp_id']}/{o['esp_id']}")

    for row in d["links"] + d["hospital_offer"] + d["cep_offer"]:
        if not row["fuente_url"]:
            errors.append(f"missing fuente_url: {row}")
    return errors


def summary(d):
    """Counts that describe the data set, as (label, value)."""
    offer = d["hospital_offer"]
    medical = {o["esp_id"] for o in offer if o["area_publicada"] == "medica"}
    surgical = {o["esp_id"] for o in offer if o["area_publicada"] == "quirurgica"}
    hospitals_per_spec = {e: {o["hosp_id"] for o in offer if o["esp_id"] == e} for e in medical | surgical}
    both_areas = [h for h in d["hospitals"]
                  if {o["area_publicada"] for o in offer if o["hosp_id"] == h["id"]} == {"medica", "quirurgica"}]
    centres = d["hospitals"] + d["ceps"]
    madrid = [c for c in centres if c["cod_ine"] == MADRID]
    return [
        ("Hospitals", len(d["hospitals"])),
        ("Specialty centres (CEP)", len(d["ceps"])),
        ("Hospitals with at least one linked centre", len({v["hosp_id"] for v in d["links"]})),
        ("Distinct specialties offered", len(medical | surgical | {o["esp_id"] for o in d["cep_offer"]})),
        ("Specialties in the medical area", len(medical)),
        ("Specialties in the surgical area", len(surgical)),
        ("Specialties offered in 3 or more hospitals", sum(len(h) >= 3 for h in hospitals_per_spec.values())),
        ("Hospitals with medical and surgical specialties", len(both_areas)),
        ("Municipalities with centres", len({c["cod_ine"] for c in centres})),
        ("Madrid centres with a district", f"{sum(bool(c['cod_distrito']) for c in madrid)} of {len(madrid)}"),
    ]


# ---------------------------------------------------------------- 3. MongoDB documents

def mongo_documents(d):
    spec_name = {e["esp_id"]: e["nombre_normalizado"] for e in d["specialties"]}

    def location(c):
        loc = {"cod_ine": c["cod_ine"], "municipio": d["municipalities"][c["cod_ine"]],
               "direccion": c["direccion"], "cp": c["cp"]}
        if c["cod_ine"] == MADRID:
            loc["distrito"] = {"cod": c["cod_distrito"], "nombre": d["districts"][c["cod_distrito"]]}
        return loc

    def sources(c):
        out = [{"tipo": "ficha_comunidad_madrid",
                "url": f"https://www.comunidad.madrid/centros/{c['slug_centros']}",
                "fecha": c["fecha_consulta"]}]
        if c["regcess_id"]:
            out.append({"tipo": "registro_centros_F01", "regcess_id": c["regcess_id"]})
        return out

    def offer_item(o, extra):
        return {"esp_id": o["esp_id"], "especialidad": spec_name[o["esp_id"]], **extra,
                "nombre_publicado": o["nombre_publicado"], "fuente_url": o["fuente_url"],
                "fecha_consulta": o["fecha_consulta"]}

    centres = []
    for h in d["hospitals"]:
        centres.append({
            "_id": h["id"], "tipo": "HOSPITAL", "nombre": h["nombre_oficial"],
            "regcess_id": h["regcess_id"] or None, "slug": h["slug_centros"],
            "web": f"https://www.comunidad.madrid/hospital/{h['codigo_web']}/" if h["codigo_web"] else None,
            "ubicacion": location(h),
            "oferta": [offer_item(o, {"area": o["area_publicada"]})
                       for o in d["hospital_offer"] if o["hosp_id"] == h["id"]],
            "fuentes": sources(h), "estado_verificacion": h["verificado"],
        })
    for c in d["ceps"]:
        centres.append({
            "_id": c["id"], "tipo": "CEP", "nombre": c["nombre_oficial"],
            "regcess_id": c["regcess_id"] or None, "slug": c["slug_centros"],
            "ubicacion": location(c),
            "hospitales_vinculados": [
                {"hosp_id": v["hosp_id"], "tipo": v["tipo_vinculo"],
                 "fuente_url": v["fuente_url"], "fecha_consulta": v["fecha_consulta"]}
                for v in d["links"] if v["cep_id"] == c["id"]],
            "oferta": [offer_item(o, {"tipo_evidencia": o["tipo_evidencia"]})
                       for o in d["cep_offer"] if o["cep_id"] == c["id"]],
            "fuentes": sources(c), "estado_verificacion": c["verificado"],
        })

    municipalities = []
    for code, name in d["municipalities"].items():
        doc = {"_id": code, "nombre": name}
        if code == MADRID:
            doc["distritos"] = [{"cod": k, "nombre": v} for k, v in d["districts"].items()]
        municipalities.append(doc)

    specialties = [{"_id": e["esp_id"], "nombre": e["nombre_normalizado"],
                    "sinonimos": [s for s in e["sinonimos"].split("|") if s],
                    "area_referencia": e["area_referencia"]} for e in d["specialties"]]
    return centres, municipalities, specialties


# ---------------------------------------------------------------- 3. Neo4j parameters

def neo4j_params(d):
    """Data for the hand-written queries in import_files/neo4j/02_carga.cypher ($municipios, ...)."""
    def centre(c):
        return {"id": c["id"], "nombre": c["nombre_oficial"], "regcess_id": c["regcess_id"] or None,
                "cod_ine": c["cod_ine"], "distrito": f"{MADRID}-{c['cod_distrito']}" if c["cod_ine"] == MADRID else None}

    return {
        "municipios": [{"cod_ine": k, "nombre": v} for k, v in d["municipalities"].items()],
        "distritos": [{"id": f"{MADRID}-{k}", "cod": k, "nombre": v} for k, v in d["districts"].items()],
        "especialidades": [{"id": e["esp_id"], "nombre": e["nombre_normalizado"]} for e in d["specialties"]],
        "hospitales": [centre(h) for h in d["hospitals"]],
        "ceps": [centre(c) for c in d["ceps"]],
        "vinculaciones": [{"cep": v["cep_id"], "hosp": v["hosp_id"], "tipo": v["tipo_vinculo"],
                           "fuente": v["fuente_url"], "fecha": v["fecha_consulta"]} for v in d["links"]],
        "oferta_hospital": [{"centro": o["hosp_id"], "esp": o["esp_id"], "area": o["area_publicada"],
                             "fuente": o["fuente_url"], "fecha": o["fecha_consulta"]} for o in d["hospital_offer"]],
        "oferta_cep": [{"centro": o["cep_id"], "esp": o["esp_id"], "evidencia": o["tipo_evidencia"],
                        "fuente": o["fuente_url"], "fecha": o["fecha_consulta"]} for o in d["cep_offer"]],
    }


def to_cypher(value):
    """Python value as a Cypher literal, on one line (cypher-shell needs each :param on one line)."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {to_cypher(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(to_cypher(x) for x in value) + "]"
    if value is None:
        return "null"
    return json.dumps(value, ensure_ascii=False)


def parameters_script(d):
    lines = ["// GENERATED by src/prepare_data.py from data/*.csv: do not edit by hand.",
             "// Manual load: paste this file before 02_carga.cypher.", ""]
    lines += [f":param {name} => {to_cypher(rows)};" for name, rows in neo4j_params(d).items()]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main

def write_json(name, data):
    path = LOAD_DIR / "mongo" / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    d = read_data()

    errors = check(d)
    if errors:
        print("Errors (nothing was generated):")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("Summary:")
    for label, value in summary(d):
        print(f"  {label}: {value}")

    centres, municipalities, specialties = mongo_documents(d)
    write_json("centros.json", centres)
    write_json("municipios.json", municipalities)
    write_json("especialidades.json", specialties)
    (LOAD_DIR / "neo4j" / "parametros.cypher").write_text(parameters_script(d), encoding="utf-8")
    print("\nNo errors. Load files written to import_files/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
