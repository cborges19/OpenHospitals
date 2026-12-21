# OpenHospitals: datos de la práctica MongoDB + Neo4j (hospitales SERMAS)

## Cómo funciona, en una línea
**`data/*.csv` (a mano, desde las fuentes) → `src/construir_carga.py` → `carga/` (lo que se importa en MongoDB y Neo4j).**

No hay descargas ni scraping automáticos. Los datos se copiaron a mano de las fuentes oficiales, y cada fila lleva su enlace (`fuente_url`) y la fecha en que se consultó (`fecha_consulta`). De qué enlace sale cada dato y qué se decidió a mano: [`data/sources/PROCEDENCIA.md`](data/sources/PROCEDENCIA.md).

## Estructura
```
data/                           ENTRADA: se edita a mano
  hospitales.csv                  6 hospitales
  centros_especialidades.csv      10 centros de especialidades (CEP)
  vinculaciones.csv               qué CEP depende de qué hospital
  especialidades.csv              catálogo de especialidades normalizadas (+ sinónimos)
  oferta_hospital.csv             especialidad y área (médica/quirúrgica) de cada hospital
  oferta_cep.csv                  especialidades de cada CEP
  municipios.csv                  5 municipios (código INE)
  distritos_madrid.csv            21 distritos de Madrid
  sources/
    fuentes.csv                   lista de fuentes oficiales (F01…F11) con su enlace
    PROCEDENCIA.md                de dónde sale cada dato, discrepancias y requisitos de la rúbrica
src/
  construir_carga.py            comprueba data/ y genera carga/ (solo Python 3, sin librerías)
  conexion.py                   conexión a MongoDB y Neo4j con las credenciales de .env
  cargar_bd.py                  carga opcional de carga/ con credenciales (opción 2)
.env.example                    plantilla de credenciales: se copia como .env (no se sube)
requirements.txt                pymongo y neo4j (solo para la opción 2 y la Parte C)
carga/                          SALIDA: se importa en las bases de datos
  informe_validacion.md           mínimos de la rúbrica (generado)
  mongo/
    centros.json, municipios.json, especialidades.json   (generados)
    cargar.sh                     importa los 3 JSON con mongoimport en Docker
  neo4j/
    01_restricciones.cypher       restricciones de unicidad (fijo)
    02_carga.cypher               nodos y relaciones con UNWIND + MERGE (generado)
    03_recuentos.cypher           recuentos e integridad (fijo)
```
**Regla:** los ficheros marcados como *generados* no se editan a mano. Se cambia el CSV de `data/` y se vuelve a ejecutar el script.

## Requisitos
- **Python 3**. Para generar `carga/` no hace falta instalar nada más.
- **MongoDB**: Atlas + Compass, o Docker en local.
- **Neo4j**: Aura (plan gratuito) o Neo4j Desktop/Browser.

### Entorno con credenciales (opcional para cargar, obligatorio para la Parte C)
La Parte C consulta MongoDB y Neo4j desde Python, así que necesita conectarse a vuestras bases de datos. Se prepara una vez:
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # y rellenar .env
```
En `.env` van `MONGO_URI` (Atlas: *Connect → Drivers*), `NEO4J_URI`, `NEO4J_USER` y `NEO4J_PASSWORD` (del fichero de credenciales que da Aura al crear la instancia). **`.env` está en `.gitignore`: nunca subas credenciales a GitHub.** Si falta alguna variable, los scripts lo dicen y se paran.

## 1. Generar los ficheros de carga
```bash
python3 src/construir_carga.py
```
Comprueba que los IDs no se repiten, que las referencias entre CSV existen, que cada vínculo y cada oferta tienen fuente y que se cumplen los mínimos de la rúbrica. Si algo falla, lo dice y **no genera nada**. Si todo está bien, escribe `carga/`.

Resultado esperado: **16 centros** (6 hospitales y 10 CEP), **5 municipios**, **19 especialidades**, **197 `OFRECE`** (94 de hospitales y 103 de CEP) y **0 errores**.

Para corregir o añadir un dato: editar el CSV de `data/` (con su `fuente_url`), volver a ejecutar el script y apuntar en `PROCEDENCIA.md` cualquier decisión tomada a mano.

## 2. Cargar los datos: dos opciones
Las dos opciones dejan exactamente lo mismo en las bases de datos. Se puede repetir la carga sin crear duplicados.

### Opción 1: a mano (sin credenciales en el repo)

#### MongoDB
Elige una de estas formas (la carga del proyecto está validada en MongoDB Atlas):

* **Atlas desde MongoDB Compass (sin terminal):**
  1. Conéctate a tu clúster en Compass (`mongodb+srv://...`). Si da error de conexión (`alert number 80`), añade tu IP actual en Atlas → **Security → Network Access** y comprueba que el clúster no esté pausado.
  2. Crea la base de datos **`hospitales`** y las 3 colecciones: `municipios`, `especialidades` y `centros`.
  3. En cada colección pulsa **Add Data → Import JSON or CSV file** e importa el archivo correspondiente de `carga/mongo/`:
     - `municipios.json` → **5** documentos
     - `especialidades.json` → **19** documentos
     - `centros.json` → **16** documentos

* **Atlas por terminal (`mongoimport`):**
  ```bash
  URI="mongodb+srv://<usuario>:<password>@<cluster>.mongodb.net"
  for col in municipios especialidades centros; do
    mongoimport --uri "$URI" --db hospitales --collection "$col" \
      --file "carga/mongo/$col.json" --jsonArray --drop
  done
  ```

* **Mongo en Docker en local:**
  ```bash
  docker start <nombre_contenedor>   # si estaba parado (ej. mongodb-local o mongo)
  ./carga/mongo/cargar.sh <usuario> <password> hospitales <nombre_contenedor>
  ```
  *(Si el contenedor se llama `mongo` y la BD `hospitales`, basta con `./carga/mongo/cargar.sh <usuario> <password>`.)*

#### Neo4j (Aura / Browser)
1. En [Neo4j Aura](https://console.neo4j.io/), si tu instancia está en estado `PAUSED`, púlsale **Resume** en `...`.
2. Abre **Studio → Query** y asegúrate de conectar la instancia arriba a la izquierda (`Connect to instance`).
3. *(Solo si tu instancia tenía datos de prueba antiguos)* vacía el grafo primero:
   ```cypher
   MATCH (n) DETACH DELETE n;
   ```
4. Copia, pega y ejecuta (`Run`) los archivos de `carga/neo4j/` **en este orden**:
   1. `01_restricciones.cypher` — crea restricciones de unicidad.
   2. `02_carga.cypher` — carga nodos y relaciones con `UNWIND` + `MERGE`.
   3. `03_recuentos.cypher` — valida los recuentos y la integridad del grafo.

**Nota del modelo:** cada hospital y cada CEP lleva doble etiqueta (`:Centro:Hospital` y `:Centro:CentroEspecialidades`) para poder consultar todos los centros juntos con `:Centro` o filtrados por tipo. No son nodos duplicados.

### Opción 2: con credenciales (un comando)
Con el entorno preparado (`.venv` + `.env`, ver *Requisitos*):
```bash
python src/cargar_bd.py            # MongoDB y Neo4j
python src/cargar_bd.py --mongo    # solo MongoDB
python src/cargar_bd.py --neo4j    # solo Neo4j
```
Recrea las 3 colecciones de MongoDB con los JSON de `carga/mongo/` y, en Neo4j, crea las restricciones y ejecuta los mismos `UNWIND` + `MERGE` que `02_carga.cypher`. Al final muestra los recuentos, que deben ser los del apartado siguiente.

## 3. Verificación de la carga
- **MongoDB**: 16 `centros`, 5 `municipios`, 19 `especialidades`.

En Neo4j, al ejecutar `03_recuentos.cypher` (o al final de `cargar_bd.py`):
- **Nodos**: 6 `Hospital`, 10 `CentroEspecialidades`, 5 `Municipio`, 21 `Distrito`, 19 `Especialidad`.
- **Relaciones**: 10 `VINCULADO_A`, 16 `UBICADO_EN`, 10 `EN_DISTRITO`, 21 `PERTENECE_A` (distrito → Madrid) y 197 `OFRECE`: 94 de hospitales (con `area` médica/quirúrgica) y 103 de CEP (con `evidencia = registro_F01_oferta_autorizada`).
- **Integridad**: 0 filas en las consultas de CEPs sin vínculo y centros de Madrid sin distrito.

## Reglas
- Oferta de hospital ≠ oferta de CEP: en `oferta_cep.csv` solo lo que consta para el propio centro (registro F01), nunca heredado del hospital.
- Especialidad ≠ actividad (una consulta de arritmias es Cardiología).
- Vinculación (`VINCULADO_A`) ≠ prestación (`OFRECE`).
- CRUD de prueba sobre una copia (`centros_trabajo`) o IDs `TEST_*`.
- Las discrepancias entre fuentes (apartado 5 de `PROCEDENCIA.md`) van a la memoria.
