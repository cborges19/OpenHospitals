# OpenHospitals: datos de la práctica MongoDB + Neo4j (hospitales SERMAS)

`manual/` es la **fuente de verdad** revisada por el grupo (cada dato con `fuente_url` y `fecha_consulta`).
Los scripts solo descargan, proponen y validan. Fuentes detalladas en `fuentes/fuentes.csv`.

## Qué sale de cada fuente
- **Registro de centros (datos.comunidad.madrid, F01)**: nº de registro (CHxxxx/CSxxxx), dirección, CP, coordenadas UTM (EPSG:25830) y oferta autorizada de cada centro (evidencia de especialidades en un CEP). **No trae nombres, ni vinculación CEP→hospital, ni área médica/quirúrgica. El 12 de Octubre no aparece.**
- **Ficha `comunidad.madrid/centros/<slug>`** (F03/F04): nombre, dirección, municipio, **distrito** y **centros dependientes**.
- **`comunidad.madrid/hospital/<codigo>/profesionales/servicios-medicos | servicios-quirurgicos`** (F05/F06): especialidades y área según cada hospital.
- **INE** (código de municipio) y **datos.madrid.es** (distritos 01–21).

## Claves comunes (iguales en CSV, MongoDB y Neo4j)
| Entidad | Clave | Atributos externos |
|---|---|---|
| Hospital | `HOSP_12OCT`… | `regcess_id`, `slug` |
| Centro de especialidades | `CEP_ORCASITAS`… | `regcess_id`, `slug` |
| Especialidad | `ESP_CARDIOLOGIA`… | `sinonimos` |
| Municipio | código INE `28079` | |
| Distrito | `28079-12` | |

El área (médica/quirúrgica) va en la relación hospital–especialidad, no en la especialidad.

## Estructura
```
fuentes/fuentes.csv     relación de fuentes
manual/                 hospitales, centros_especialidades, vinculaciones, especialidades (+sinónimos),
                        oferta_hospital, oferta_cep, municipios, distritos_madrid
data/raw/<fuente>/<fecha>/   descargas sin tocar + _meta.json (url, fecha, sha256)
data/interim/           propuestas automáticas para revisar
data/processed/mongo/   JSON para mongoimport + informe_validacion.md
scripts/                01_descargar · 02_extraer_regcess · 03_scrape_comunidad · 04_construir · 05_generar_cypher
mongo/cargar.sh         mongoimport en Docker
neo4j/                  01_restricciones · 02_carga (generado, UNWIND+MERGE) · 03_recuentos
```

## Flujo
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
python scripts/01_descargar.py
python scripts/02_extraer_regcess.py --buscar "Alcarria"   # localizar nº de registro
python scripts/02_extraer_regcess.py
python scripts/03_scrape_comunidad.py
#  revisar data/interim/ y pasar a manual/ lo que se use
python scripts/04_construir.py        # JSON Mongo + CSV Neo4j + validación de la rúbrica
python scripts/05_generar_cypher.py
./mongo/cargar.sh <usuario> <password>
#  Neo4j Browser: 01_restricciones → 02_carga → 03_recuentos
```

## Reglas
- Oferta de hospital ≠ oferta de CEP: en `oferta_cep.csv` solo lo comprobado en el propio centro.
- Especialidad ≠ actividad (una consulta de arritmias es Cardiología).
- Vinculación (`VINCULADO_A`) ≠ prestación (`OFRECE`).
- CRUD de prueba sobre una copia (`centros_trabajo`) o IDs `TEST_*`.
- Las discrepancias de `informe_validacion.md` van a la memoria.
