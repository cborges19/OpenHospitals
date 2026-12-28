# OpenHospitals: SERMAS hospital data for MongoDB + Neo4j (Madrid, Spain)

> **Data origin: Spain.** All data describes public hospitals and specialty centres of the **Madrid regional health service (SERMAS, Comunidad de Madrid, Spain)** and comes from **Spanish public institutions** (Comunidad de Madrid, Ayuntamiento de Madrid and INE). Because the sources are in Spanish, the data keeps its original Spanish names: hospitals, specialties, municipalities, CSV columns, MongoDB fields and Neo4j labels (`centros`, `oferta`, `OFRECE`…). Code and documentation are in English. Full details and a glossary of Spanish terms: [`data/sources/sources.md`](data/sources/sources.md).

## How it works, in one line
**`data/*.csv` (by hand, from the sources) → `src/prepare_data.py` → `import_files/` (what is imported into MongoDB and Neo4j).**

There are no automatic downloads or scraping. The data was copied by hand from the official Spanish sources. Links and offers have their source link (`fuente_url`) and the date it was checked (`fecha_consulta`) in every row. Which link each value comes from and what was decided by hand: [`data/sources/sources.md`](data/sources/sources.md).

## Structure
```
data/                           INPUT: edited by hand (Spanish data)
  hospitales.csv                  6 hospitals
  centros_especialidades.csv      10 specialty centres (CEP)
  vinculaciones.csv               which CEP depends on which hospital
  especialidades.csv              catalogue of normalised specialties (+ synonyms)
  oferta_hospital.csv             specialty and area (medical/surgical) of each hospital
  oferta_cep.csv                  specialties of each CEP
  municipios.csv                  5 municipalities (INE code)
  distritos_madrid.csv            21 districts of Madrid
  sources/
    fuentes.csv                   list of official Spanish sources (F01…F09) with their links
    sources.md                    data provenance and discrepancies between sources
src/
  prepare_data.py               checks data/ and generates import_files/ (plain Python 3, no libraries)
  connection.py                 MongoDB and Neo4j connection using the credentials in .env
  load_db.py                    optional load of import_files/ using credentials (option 2)
  combined_query.py             combined MongoDB + Neo4j query
.env.example                    credentials template: copy it to .env (never committed)
requirements.txt                pymongo and neo4j (only for option 2 and the combined queries)
import_files/                   OUTPUT: imported into the databases
  mongo/
    centros.json, municipios.json, especialidades.json   (generated)
  neo4j/
    01_restricciones.cypher       uniqueness constraints (fixed)
    parametros.cypher             the data as Cypher parameters (generated)
    02_carga.cypher               nodes and relationships with UNWIND + MERGE (written by hand)
    03_recuentos.cypher           counts, integrity checks and summary (fixed)
queries/                        queries on the loaded data (written by hand)
  mongo/
    01_crud.js                    inserts, updates and deletes on working copies
    02_queries.js                 read queries
    03_aggregations.js            aggregation pipelines
    04_indexes.js                 indexes with explain() before and after
  neo4j/
    01_structural.cypher          centres, municipalities, districts and links
    02_areas.cypher               medical and surgical areas
    03_connections.cypher         paths between centres
```
**Rule:** files marked as *generated* are never edited by hand. Change the CSV in `data/` and run the script again.

## Get the code
```bash
git clone https://github.com/cborges19/OpenHospitals.git
cd OpenHospitals
```

## Requirements
- **Python 3**. Nothing else is needed to generate `import_files/`.
- **MongoDB**: Atlas + Compass.
- **Neo4j**: Aura (free tier) or Neo4j Desktop/Browser.

### Environment with credentials (optional for loading, required for the combined queries)
The combined queries use MongoDB and Neo4j from Python, so they need to connect to your databases. Set it up once:
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then fill in .env
```
`.env` is filled in **only once** (after that, no command asks for credentials). Activate `.venv` again in every new terminal before running the `python` commands.

| Variable | Where it comes from |
|---|---|
| `MONGO_HOST` | Atlas → *Connect → Drivers*: the part after `@`, e.g. `cluster0.xxxxx.mongodb.net` |
| `MONGO_USER`, `MONGO_PASSWORD` | Your Atlas `db_user` and `db_password` (*Database Access*). The password may contain `@`, `/` or `:`: the script encodes it |
| `MONGO_DB` | Database name (default `OpenHospitals`) |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` | Credentials file Aura downloads when you create the instance. In new instances the user and the database are the instance id, not `neo4j` |

Aura credentials are only needed for option 2 and the combined queries: if you load Neo4j by pasting the `.cypher` files into Aura, they are not used. **`.env` is in `.gitignore`: never push credentials to GitHub.** If a variable is missing, still holds a placeholder such as `<db_password>`, or the connection fails, the scripts say so and stop.

## 1. Prepare the load files
```bash
python3 src/prepare_data.py
```
It checks that IDs are not repeated, that references between CSVs exist, that no specialty is written twice or offer row repeated, that every hospital area is medical or surgical, and that every link and every offer has a source. It also prints a summary of counts (hospitals, linked centres, specialties by area, specialties in 3 or more hospitals, municipalities…). If anything fails, it says so and **generates nothing**. If everything is fine, it writes `import_files/`. It does **not** connect to any database: loading is step 2. Run it only after changing a CSV.

Expected result: **16 centres** (6 hospitals and 10 CEPs), **5 municipalities**, **19 specialties**, **197 `OFRECE`** (94 from hospitals and 103 from CEPs) and **0 errors**.

To fix or add data: edit the CSV in `data/` (with its `fuente_url`), run the script again, and record any decision made by hand in `sources.md`.

## 2. Load the data: two options
Both options leave exactly the same data in the databases. The load can be repeated without creating duplicates.

### Option 1: by hand (no credentials in the repo)

#### MongoDB
Choose one of these ways:

* **Atlas from MongoDB Compass (no terminal):**
  1. Connect to your cluster in Compass (`mongodb+srv://...`). If you get a connection error (`alert number 80`), add your current IP in Atlas → **Security → Network Access** and check that the cluster is not paused.
  2. Create the **`OpenHospitals`** database and the 3 collections: `municipios`, `especialidades` and `centros`.
  3. In each collection click **Add Data → Import JSON or CSV file** and import the matching file from `import_files/mongo/`:
     - `municipios.json` → **5** documents
     - `especialidades.json` → **19** documents
     - `centros.json` → **16** documents

* **Atlas from the terminal:** use *Option 2* (`python src/load_db.py --mongo`). It reads the credentials from `.env` and does not need `mongoimport` installed.


#### Neo4j (Aura / Browser)
1. In [Neo4j Aura](https://console.neo4j.io/), if your instance is `PAUSED`, click **Resume** in the `...` menu.
2. Open **Studio → Query** and make sure the instance is connected at the top left (`Connect to instance`).
3. *(Only if your instance had old test data)* empty the graph first:
   ```cypher
   MATCH (n) DETACH DELETE n;
   ```
4. Copy, paste and run (`Run`) the files in `import_files/neo4j/` **in this order**:
   1. `01_restricciones.cypher`: creates the uniqueness constraints.
   2. `parametros.cypher`: loads the data from the CSVs as parameters (`$municipios`, `$hospitales`…).
   3. `02_carga.cypher`: creates nodes and relationships from those parameters with `UNWIND` + `MERGE`.
   4. `03_recuentos.cypher`: checks the counts and the integrity of the graph.

**Model note:** every hospital and every CEP has two labels (`:Centro:Hospital` and `:Centro:CentroEspecialidades`), so all centres can be queried together with `:Centro` or filtered by type. They are not duplicate nodes.

### Option 2: with credentials (one command)
With the environment set up (`.venv` + `.env`, see *Requirements*):
```bash
python src/load_db.py            # MongoDB and Neo4j
python src/load_db.py --mongo    # MongoDB only
python src/load_db.py --neo4j    # Neo4j only
```
It asks for no credentials and does not need `mongoimport`: everything is read from `.env`. It recreates the 3 MongoDB collections from the JSON files in `import_files/mongo/` and, in Neo4j, creates the constraints and runs `02_carga.cypher`, passing the same data that `parametros.cypher` holds. At the end it prints the counts, which must match the next section.

Neo4j is not emptied first: if you removed rows from a CSV, run `MATCH (n) DETACH DELETE n;` in Aura before loading again.

## 3. Checking the load
- **MongoDB**: 16 `centros`, 5 `municipios`, 19 `especialidades`.

In Neo4j, when running `03_recuentos.cypher` (or at the end of `load_db.py`):
- **Nodes**: 6 `Hospital`, 10 `CentroEspecialidades`, 5 `Municipio`, 21 `Distrito`, 19 `Especialidad`.
- **Relationships**: 10 `VINCULADO_A`, 16 `UBICADO_EN`, 10 `EN_DISTRITO`, 21 `PERTENECE_A` (district → Madrid) and 197 `OFRECE`: 94 from hospitals (with medical/surgical `area`) and 103 from CEPs (with `evidencia = registro_F01_oferta_autorizada`).
- **Integrity**: 0 rows in the queries for CEPs without a link and Madrid centres without a district.
- **Summary**: 5 hospitals with a linked centre, 9 medical and 9 surgical specialties, 17 specialties in 3 or more hospitals, 6 hospitals with both areas, 5 municipalities.

## 4. Queries
The files in `queries/` are run after loading the data. Each section has a comment saying what it answers.
- **MongoDB**: open the **mongosh** console in Compass (`>_` at the bottom), run `use OpenHospitals` (or your `MONGO_DB`), and paste the file or one section of it. In `02_queries.js` and `03_aggregations.js`, paste one block at a time: Compass only shows the last result. No installation is needed.
- **Neo4j**: paste the queries in Aura (**Studio → Query**) or Neo4j Browser.
- `01_crud.js` works on copies (`centros_copia` and `especialidades_copia`), created at the start and dropped at the end, so the loaded data is never changed.
- `04_indexes.js` creates the indexes on `centros`. It also creates a temporary collection of 50,000 test documents and drops it at the end.
- Indexes are lost when `load_db.py` reloads the collections: run `04_indexes.js` again after a reload.

## 5. Combined MongoDB + Neo4j query
`src/combined_query.py` answers one question with both databases: which centres in the catalogue record a given specialty, in the medical or the surgical area, in a municipality or in a district of Madrid. MongoDB selects and describes the centres; their ids (the same in both databases) go to Neo4j, which shows how each centre is linked (`VINCULADO_A`, `UBICADO_EN`, `EN_DISTRITO`, `OFRECE`) and which other centres record the same offer outside the chosen place. It needs the `.env` credentials and `pip install -r requirements.txt`, and both databases loaded (step 2).

```bash
python src/combined_query.py --demo
python src/combined_query.py --specialty ESP_CARDIOLOGIA --area medica --district Usera
python src/combined_query.py --specialty ESP_CARDIOLOGIA --area medica --municipality Getafe
```

- `--demo` runs, in order, the three cases documented in the report, with no other arguments: Dermatology (`ESP_DERMATOLOGIA`), surgical area, Madrid (8 centres found, 3 more outside Madrid); Cardiology (`ESP_CARDIOLOGIA`), medical area, Usera district (2 centres, 11 more outside the district); and Cardiology, medical area, Villaverde district (0 centres, 13 more where it is recorded).
- A single search takes `--specialty` (the normalised id from `data/especialidades.csv`, e.g. `ESP_CARDIOLOGIA`), `--area medica|quirurgica` and, optionally, one place: `--municipality` (Madrid, Getafe, Móstoles, Alcalá de Henares or Colmenar Viejo) or `--district` (a district of Madrid, e.g. Usera), not both. Without a place it searches all the centres in the catalogue. If the specialty, municipality or district does not exist in the data, the script stops and says so instead of returning an empty list.
- CEPs do not publish an area, so a CEP is included when the specialty is recorded at the centre itself and the reference area of that specialty (`area_referencia` in `especialidades`) is the requested one or `variable`; its area is shown as not published. The area is never inherited from its linked hospital, just as the offer is not. La Paz does not publish areas either: its medical/surgical split was assigned by the group.
- No results in a place does not mean the service does not exist there: it may not be published, or could not be checked for that centre. The query is informative only, not a medical indication or a referral route.


