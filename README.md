# OpenHospitals: datos de la práctica MongoDB + Neo4j (hospitales SERMAS)

`manual/` es la **fuente de verdad** revisada por el grupo (cada dato con `fuente_url` y `fecha_consulta`).
Los scripts solo descargan, proponen y validan. Fuentes detalladas en `fuentes/fuentes.csv`.

## Qué sale de cada fuente
- **Registro de centros (datos.comunidad.madrid, F01)**: nº de registro (`CHxxxx`/`CSxxxx`), dirección, CP, coordenadas UTM (EPSG:25830) y oferta autorizada de cada centro (evidencia de especialidades en un CEP). **No trae nombres, ni vinculación CEP→hospital, ni área médica/quirúrgica. El 12 de Octubre no aparece.**
- **Ficha `comunidad.madrid/centros/<slug>`** (F03/F04): nombre, dirección, municipio, **distrito** y **centros dependientes**.
- **`comunidad.madrid/hospital/<codigo>/profesionales/servicios-medicos | servicios-quirurgicos`** (F05/F06): especialidades y área según cada hospital.
- **INE** (código de municipio) y **datos.madrid.es** (distritos 01–21).

> **Nota sobre `oferta_cep.csv`:** las fuentes oficiales consultadas confirman la vinculación administrativa de cada CEP a su hospital de referencia, pero no desglosan qué especialidades concretas se pasan en cada CEP. Por eso `oferta_cep.csv` se mantiene vacío y se documenta como dato no publicado en la memoria.

## Claves comunes (iguales en CSV, MongoDB y Neo4j)
| Entidad | Clave | Atributos externos |
|---|---|---|
| Hospital | `HOSP_12OCT`… | `regcess_id`, `slug` |
| Centro de especialidades | `CEP_ORCASITAS`… | `regcess_id`, `slug` |
| Especialidad | `ESP_CARDIOLOGIA`… | `sinonimos` |
| Municipio | código INE `28079` | |
| Distrito | `28079-12` | |

El área (médica/quirúrgica) va en la relación hospital–especialidad (`OFRECE`), no en la especialidad.

## Estructura
```
fuentes/fuentes.csv          relación de fuentes
manual/                      hospitales, centros_especialidades, vinculaciones, especialidades (+sinónimos),
                             oferta_hospital, oferta_cep, municipios, distritos_madrid
data/raw/<fuente>/<fecha>/   descargas sin tocar + _meta.json (url, fecha, sha256)
data/interim/                propuestas automáticas para revisar
data/processed/mongo/        JSON para MongoDB (municipios, especialidades, centros) + informe_validacion.md
scripts/                     01_descargar · 02_extraer_regcess · 03_scrape_comunidad · 04_construir · 05_generar_cypher
mongo/cargar.sh              carga reproducible con mongoimport en Docker
neo4j/                       01_restricciones · 02_carga (generado, UNWIND+MERGE) · 03_recuentos
```

## Requisitos previos (si entras de cero)
- **Python 3** (con `venv` y `pip`).
- **MongoDB**: una instancia propia en [MongoDB Atlas](https://www.mongodb.com/atlas) + **MongoDB Compass** (o `mongoimport`), **o** bien Docker si quieres cargarlo en local.
- **Neo4j**: una instancia propia en [Neo4j Aura](https://console.neo4j.io/) (plan gratuito) **o** Neo4j Desktop/Browser.
- *(Seguridad)* **Nunca subas URIs con contraseña ni credenciales a GitHub.** Si el equipo comparte instancia, pasad las credenciales por privado.

## Flujo completo (reproducible desde cero)

### 1. Entorno Python
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Descarga y revisión de datos *(opcional si `manual/` ya está cerrado)*
Solo es necesario ejecutarlo si quieres regenerar las descargas y propuestas automáticas en `data/interim/`:
```bash
python3 scripts/01_descargar.py
python3 scripts/02_extraer_regcess.py --buscar "Alcarria"   # localizar nº de registro
python3 scripts/02_extraer_regcess.py
python3 scripts/03_scrape_comunidad.py
# Revisar data/interim/ y pasar a manual/ lo que proceda
```

### 3. Generar los JSON de MongoDB y el script Cypher de Neo4j
```bash
python3 scripts/04_construir.py        # Genera JSON Mongo + CSV Neo4j + informe de validación
python3 scripts/05_generar_cypher.py   # Genera neo4j/02_carga.cypher (UNWIND + MERGE)
```
Resultado esperado: **16 centros** (6 hospitales, 10 CEPs), **5 municipios**, **17 especialidades usadas** y **0 errores** (los avisos de centros sin nº de registro en F01 se documentan en la memoria).

### 4. Cargar MongoDB
Elige una de estas opciones (la carga del proyecto está validada en MongoDB Atlas):

* **Opción A — MongoDB Atlas desde MongoDB Compass (sin Docker):**
  1. Conéctate a tu clúster en Compass (`mongodb+srv://...`). Si da error de conexión (`alert number 80`), añade tu IP actual en Atlas → **Security → Network Access** y comprueba que el clúster no esté pausado.
  2. Crea la base de datos **`hospitales`** y las 3 colecciones: `municipios`, `especialidades` y `centros`.
  3. En cada colección pulsa **Add Data → Import JSON or CSV file** e importa el archivo correspondiente de `data/processed/mongo/`:
     - `municipios.json` → **5** documentos
     - `especialidades.json` → **17** documentos
     - `centros.json` → **16** documentos

* **Opción B — MongoDB Atlas por terminal (`mongoimport`, idempotente):**
  ```bash
  URI="mongodb+srv://<usuario>:<password>@<cluster>.mongodb.net"
  for col in municipios especialidades centros; do
    mongoimport --uri "$URI" --db hospitales --collection "$col" \
      --file "data/processed/mongo/$col.json" --jsonArray --drop
  done
  ```

* **Opción C — Docker local con el script del repo:**
  ```bash
  docker start <nombre_contenedor>   # si estaba parado (ej. mongodb-local o mongo)
  ./mongo/cargar.sh <usuario> <password> hospitales <nombre_contenedor>
  ```
  *(Si el contenedor se llama `mongo` y la BD `hospitales`, basta con `./mongo/cargar.sh <usuario> <password>`.)*

### 5. Cargar Neo4j (Aura / Browser)
1. En [Neo4j Aura](https://console.neo4j.io/), si tu instancia está en estado `PAUSED`, púlsale **Resume** en `...`.
2. Abre **Studio → Query** y asegúrate de conectar la instancia arriba a la izquierda (`Connect to instance`).
3. *(Solo si tu instancia tenía datos de prueba antiguos)* vacía el grafo primero:
   ```cypher
   MATCH (n) DETACH DELETE n;
   ```
4. Copia, pega y ejecuta (`Run`) los archivos de `neo4j/` **en este orden**:
   1. `01_restricciones.cypher` — crea restricciones de unicidad.
   2. `02_carga.cypher` — carga nodos y relaciones con `UNWIND` + `MERGE`.
   3. `03_recuentos.cypher` — valida los recuentos y la integridad del grafo.

**Nota del modelo:** cada hospital y cada CEP lleva doble etiqueta (`:Centro:Hospital` y `:Centro:CentroEspecialidades`) para poder consultar todos los centros juntos con `:Centro` o filtrados por tipo. No son nodos duplicados.

## Verificación de la carga en Neo4j
Al ejecutar `03_recuentos.cypher`:
- **Nodos**: 6 `Hospital`, 10 `CentroEspecialidades`, 5 `Municipio`, 21 `Distrito`, 17 `Especialidad` (o 19 si se incluyen las no usadas).
- **Relaciones**: 10 `VINCULADO_A`, 16 `UBICADO_EN`, 10 `EN_DISTRITO` y las `OFRECE` de los hospitales (con propiedad `area`: médica/quirúrgica).
- **Integridad**: 0 filas en las consultas de CEPs sin vínculo y centros de Madrid sin distrito.

## Reglas
- Oferta de hospital ≠ oferta de CEP: en `oferta_cep.csv` solo lo comprobado en el propio centro.
- Especialidad ≠ actividad (una consulta de arritmias es Cardiología).
- Vinculación (`VINCULADO_A`) ≠ prestación (`OFRECE`).
- CRUD de prueba sobre una copia (`centros_trabajo`) o IDs `TEST_*`.
- Las discrepancias de `informe_validacion.md` van a la memoria.