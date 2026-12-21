# Procedencia de los datos

Para cada CSV de `data/`, este documento recoge **de qué enlace sale cada dato**, **qué se decidió a mano** y **qué requisito de la rúbrica cubre**.
Todos los datos se copiaron a mano desde las fuentes oficiales: no hay descargas ni scraping automáticos. Cada fila de los CSV lleva su enlace (`fuente_url`) y la fecha en que se consultó (`fecha_consulta`).
Última revisión de las fuentes: 21/12/2026.

**Flujo:** `data/*.csv` (a mano) → `python3 src/construir_carga.py` → `carga/` (lo que se importa en MongoDB y Neo4j).

Índice:
1. [Las fuentes (qué es F01, F02…)](#1-las-fuentes)
2. [De dónde sale cada CSV](#2-de-dónde-sale-cada-csv)
3. [Enlaces concretos de cada centro](#3-enlaces-concretos-de-cada-centro)
4. [Requisitos de la rúbrica y su evidencia](#4-requisitos-de-la-rúbrica-y-su-evidencia)
5. [Discrepancias y decisiones tomadas a mano](#5-discrepancias-y-decisiones-tomadas-a-mano)
6. [Qué columna se carga y dónde](#6-qué-columna-se-carga-y-dónde)

---

## 1. Las fuentes

**F01, F02…** son etiquetas que pusimos nosotros (F = fuente) para no repetir la URL completa. La lista completa, con el CSV en el que se usa cada una, está en [`fuentes.csv`](fuentes.csv). Solo figuran las fuentes que se han usado de verdad.

| Código | Qué es | Quién lo publica | Enlace |
|---|---|---|---|
| F01 | Registro de centros sanitarios (CSV) | Comunidad de Madrid | https://datos.comunidad.madrid/dataset/d8a0a444-adf5-4c04-8999-0eac3de52cb7/resource/2948b4da-8b39-42b7-b667-779a5284f39d/download/centros_servicios_establecimientos_sanitarios.csv |
| F02 | Red de hospitales del SERMAS | Comunidad de Madrid | https://www.comunidad.madrid/salud/hospitales-red-servicio-madrileno-salud |
| F03 | Ficha de cada hospital | Comunidad de Madrid | `https://www.comunidad.madrid/centros/<hospital>` (ver [apartado 3](#3-enlaces-concretos-de-cada-centro)) |
| F04 | Ficha de cada centro de especialidades | Comunidad de Madrid | `https://www.comunidad.madrid/centros/<centro>` (ver apartado 3) |
| F05 | Servicios médicos de cada hospital | Comunidad de Madrid | `https://www.comunidad.madrid/hospital/<hospital>/profesionales/servicios-medicos` |
| F06 | Servicios quirúrgicos de cada hospital | Comunidad de Madrid | `https://www.comunidad.madrid/hospital/<hospital>/profesionales/servicios-quirurgicos` |
| F07 | Cartera o lista general de servicios del hospital (cuando no hay F05/F06 separadas) | Comunidad de Madrid | p. ej. https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios |
| F08 | Códigos de municipio | INE | https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx |
| F09 | Distritos de Madrid (nombres y mapa) | Ayuntamiento de Madrid | https://datos.madrid.es/dataset/300497-0-distritos-municipales-madrid |
| F11 | Lista oficial de especialidades (RD 589/2022) | BOE | https://www.boe.es/ |

---

## 2. De dónde sale cada CSV

Todos los CSV de `data/` están hechos **a mano**: se abrió el enlace de la fuente y se copió el dato. La columna **Notas** recoge con qué se ha contrastado cada dato y las discrepancias encontradas.

| CSV | Dato | Enlace del que sale | Notas |
|---|---|---|---|
| `hospitales.csv` | Nombre oficial | F03, ficha del hospital | Los 6 coinciden con F03 |
| | Dirección y CP | F03 y F01 | Príncipe de Asturias: F01 y F03 no coinciden (apartado 5) |
| | Nº de registro (`regcess_id`) | F01, buscando por dirección (F01 no trae nombres). Para el 12 de Octubre, el [buscador REGCESS del Ministerio](https://regcess.mscbs.es/regcessWeb/) | 6 de 6. El 12 de Octubre (CH0023) figura en F01 con su dirección administrativa (Glorieta de Málaga 11) |
| | Municipio (`cod_ine`) | F08 (INE) | |
| | Distrito | F09 (F03 no lo da para hospitales) | Comprobado con el mapa de distritos de F09 |
| | Web del hospital (`codigo_web`) | Parte de la URL de F05/F06 | |
| `centros_especialidades.csv` | Nombre oficial | F04, ficha del centro | Los 10 coinciden con F04 |
| | Dirección y CP | F04 y F01 | Villaverde Cruce corregido a 28021. José Marvá pendiente (apartado 5) |
| | Nº de registro | F01, buscando por dirección | 8 de 10. Villaverde Cruce y Coronel de Palma no aparecen |
| | Municipio | F04 + F08 | |
| | Distrito | F04 (texto) + F09 (mapa) | Los 7 de Madrid coinciden con el mapa. Avda. Portugal: F04 dice Moncloa y el mapa, Latina |
| `vinculaciones.csv` | Qué centro depende de qué hospital | F03, sección "centros dependientes" de la ficha del hospital | Las 10 salen en F03 |
| `especialidades.csv` | Nombre normalizado | F11 (BOE, RD 589/2022) | Lista de referencia |
| | Sinónimos | Nombres tal como los escribe cada hospital en F05/F06/F07 y F01 | El script da error si dos especialidades se escriben igual |
| `oferta_hospital.csv` | Especialidad y área (médica/quirúrgica) de cada hospital | F05/F06 (4 hospitales), F07 (Móstoles) y la página general de La Paz | 5 hospitales publican el área. La Paz no la separa (apartado 5) |
| `oferta_cep.csv` | Especialidades de cada centro de especialidades | F01: columna `oferta_asistecial` del registro de cada centro | 103 filas en 8 centros. Modesto Lafuente (apartado 5) |
| `municipios.csv` | Código y nombre de los 5 municipios | F08 | Coinciden con `diccionario26.xlsx` del INE |
| `distritos_madrid.csv` | Código y nombre de los 21 distritos | F09 | Coinciden (solo cambian los espacios en "Fuencarral - El Pardo") |

---

## 3. Enlaces concretos de cada centro

### Hospitales
| Hospital | Ficha (F03): nombre, dirección y centros dependientes | Especialidades: área médica | Especialidades: área quirúrgica |
|---|---|---|---|
| 12 de Octubre | https://www.comunidad.madrid/centros/hospital-universitario-12-octubre | https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos |
| Clínico San Carlos | https://www.comunidad.madrid/centros/hospital-clinico-san-carlos | https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos |
| La Paz | https://www.comunidad.madrid/centros/hospital-universitario-paz | https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia (una sola lista, **sin separar áreas**) | (no existe) |
| Móstoles | https://www.comunidad.madrid/centros/hospital-universitario-mostoles | https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios (sección "Servicios Médicos") | misma página, sección "Servicios Quirúrgicos" |
| Príncipe de Asturias | https://www.comunidad.madrid/centros/hospital-universitario-principe-asturias | https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos |
| Getafe | https://www.comunidad.madrid/centros/hospital-universitario-getafe | https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos |

### Centros de especialidades
| Centro | Ficha (F04): nombre, dirección, municipio y distrito | Hospital del que depende (según F03) |
|---|---|---|
| CEP Carabanchel Alto | https://www.comunidad.madrid/centros/centro-especialidades-periferico-carabanchel-alto | 12 de Octubre |
| CEP Villaverde Cruce | https://www.comunidad.madrid/centros/centro-especialidades-periferico-villaverde-cruce | 12 de Octubre |
| CEP Orcasitas | https://www.comunidad.madrid/centros/centro-especialidades-periferico-orcasitas | 12 de Octubre |
| CEP Modesto Lafuente | https://www.comunidad.madrid/centros/centro-especialidades-periferico-modesto-lafuente | Clínico San Carlos |
| CEP Avenida de Portugal | https://www.comunidad.madrid/centros/centro-especialidades-periferico-avenida-portugal | Clínico San Carlos |
| CEP José Marvá | https://www.comunidad.madrid/centros/centro-especialidades-periferico-jose-marva | La Paz |
| CEP Peña Grande | https://www.comunidad.madrid/centros/centro-especialidades-periferico-pena-grande | La Paz |
| CEP Colmenar Viejo Sur | https://www.comunidad.madrid/centros/centro-especialidades-periferico-colmenar-viejo-sur | La Paz |
| CEP Coronel de Palma | https://www.comunidad.madrid/centros/centro-especialidades-periferico-coronel-palma | Móstoles |
| CIDT Francisco Díaz | https://www.comunidad.madrid/centros/centro-integral-diagnostico-tratamiento-francisco-diaz | Príncipe de Asturias |

---

## 4. Requisitos de la rúbrica y su evidencia

| Requisito (Parte A.2 salvo que se indique) | Mínimo | Tenemos | Fichero | Evidencia |
|---|---|---|---|---|
| Hospitales de la red SERMAS con nombre, municipio, dirección y enlace | 6 | 6 | `hospitales.csv` | F03 de cada hospital (apartado 3) |
| Centros de especialidades con municipio, dirección y fuente | 8 | 10 (9 CEP + 1 CIDT) | `centros_especialidades.csv` | F04 de cada centro |
| Centros vinculados a hospitales distintos | 4 hospitales | 5 | `vinculaciones.csv` | F03, "centros dependientes" |
| Especialidades distintas, sin duplicados por escritura | 10 | 19 (17 en hospitales) | `especialidades.csv` + `oferta_hospital.csv` | F05/F06/F07; el script comprueba los duplicados |
| Especialidades del área médica | 4 | 9 | `oferta_hospital.csv` | F05 |
| Especialidades del área quirúrgica | 4 | 9 | `oferta_hospital.csv` | F06 |
| Especialidades ofrecidas en 3 o más hospitales | 3 | 17 | `oferta_hospital.csv` | F05/F06/F07 |
| Cada hospital con al menos 1 médica y 1 quirúrgica | 6/6 | 6/6 | `oferta_hospital.csv` | F05/F06/F07; en La Paz el área la asigna el grupo (apartado 5) |
| Municipios distintos | 3 | 5 | `municipios.csv` | F08 (INE) |
| Distrito de los centros de Madrid | todos | 10/10 | `hospitales.csv`, `centros_especialidades.csv` | F04 + mapa de F09 |
| CEP: solo especialidades comprobadas en el propio centro | — | 103 en 8 centros | `oferta_cep.csv` | Oferta autorizada en F01 para el registro del propio centro ([apartado 5](#por-qué-la-oferta-de-los-cep-sale-del-registro-f01)) |
| Scripts o ficheros para crear los registros y relación de fuentes | sí | sí | `src/construir_carga.py`, `carga/`, `fuentes.csv`, este documento | — |

`src/construir_carga.py` vuelve a calcular esta tabla cada vez que se ejecuta y la escribe en `carga/informe_validacion.md`. Si algún mínimo no se cumple, no genera nada.

---

## 5. Discrepancias y decisiones tomadas a mano

| Tema | Qué pasa | Qué hay en `data/` | Qué hacer |
|---|---|---|---|
| **La Paz: áreas** | Su web lista los 32 servicios sin separar médico y quirúrgico | 9 médicas y 8 quirúrgicas, por criterio del grupo | **Justificarlo en la memoria**: la rúbrica pide respetar lo que publica cada hospital |
| Modesto Lafuente: registro privado | Su registro en F01 (CS19409, a 4 m del centro) figura como "Privado No Benéfico", aunque el CEP es público | Sus 14 especialidades en `oferta_cep.csv`, con aviso en `notas` | Comprobar que el registro es el del CEP. Si no lo es, quitar esas 14 filas |
| José Marvá: CP | F04 dice 28020. F01 (registro CS8138, un *consultorio*) dice 28039 | 28039 | Decidir y comprobar que CS8138 es de verdad el CEP |
| Príncipe de Asturias: dirección | F01: Ctra. de Meco s/n, 28805. F03: Ctra. Alcalá-Meco s/n, 28802 | La de F01 | Documentar |
| Avda. Portugal: distrito | F04 dice Moncloa, pero su ubicación (Avda. de Portugal 155) cae en Latina según el mapa de distritos de F09 | Latina | Documentar |
| Villaverde Cruce: CP | El último commit tenía 28041. F04 dice 28021 | **Corregido a 28021** | — |
| Sin nº de registro en F01 | Villaverde Cruce (no hay ningún centro público a menos de 290 m) y Coronel de Palma (a 12 m solo está el centro de salud CS9626) | Vacío. Por eso estos 2 centros no tienen oferta | Documentar |
| Dependencia rara en F01 | Carabanchel Alto (estatal), Modesto Lafuente (privado no benéfico) y Avda. Portugal (otro CESS autonómico) | — | Comprobar que el registro es el del CEP y no de otro centro en la misma dirección |

### Por qué la oferta de los CEP sale del registro F01

La rúbrica dice que en un CEP solo se incluyen las especialidades que se haya podido comprobar que se ofrecen **en el propio centro**, y que la vinculación a un hospital no basta.

- Las fichas de los CEP en comunidad.madrid (F04) **no** dicen qué especialidades atienden.
- El registro oficial de centros sanitarios de la Comunidad de Madrid (F01) sí lo dice. Para cada centro, identificado por su número de registro, enumera la **oferta asistencial que la Consejería de Sanidad le tiene autorizada**. Es información del propio centro, no heredada del hospital.
- Por eso `oferta_cep.csv` toma de F01 las especialidades del catálogo autorizadas en el registro de cada CEP, con `tipo_evidencia = registro_F01_oferta_autorizada`.
- **Limitación, para la memoria:** "autorizada" quiere decir que el centro tiene permiso para prestarla, no que haya consulta abierta hoy. Además, el registro hay que localizarlo por dirección, porque F01 no trae nombres. En 2 centros no se ha encontrado (no tienen oferta) y en uno es dudoso (Modesto Lafuente).
- En Neo4j esto se distingue en la relación `OFRECE`: la de los hospitales lleva `area` y `evidencia = servicio_publicado_hospital`, y la de los CEP no lleva área y lleva `evidencia = registro_F01_oferta_autorizada`.

---

## 6. Qué columna se carga y dónde

Lo que no aparece en esta tabla (por ejemplo, la columna `notas`) es documentación para el grupo y **no se carga** en ninguna base de datos.

| CSV y columna | MongoDB | Neo4j |
|---|---|---|
| `hospitales` / `centros_especialidades`: `hosp_id` / `cep_id` | `centros._id` | `(:Centro {id})` |
| `nombre_oficial` | `centros.nombre` | `.nombre` |
| `regcess_id` | `centros.regcess_id` y `centros.fuentes[]` | `.regcess_id` |
| `slug_centros` | `centros.slug` y enlace en `centros.fuentes[].url` | — |
| `codigo_web` (solo hospitales) | `centros.web` | — |
| `cod_ine` | `centros.ubicacion.cod_ine` y `.municipio` | `-[:UBICADO_EN]->(:Municipio)` |
| `cod_distrito` (solo Madrid) | `centros.ubicacion.distrito` | `-[:EN_DISTRITO]->(:Distrito)` |
| `direccion`, `cp` | `centros.ubicacion.direccion`, `.cp` | — |
| `fecha_consulta` | `centros.fuentes[].fecha` | — |
| `verificado` | `centros.estado_verificacion` | — |
| `notas` | — | — |
| `vinculaciones`: todas | `centros.hospitales_vinculados[]` (en el CEP) | `(:CentroEspecialidades)-[:VINCULADO_A {tipo, fuente, fecha}]->(:Hospital)` |
| `especialidades`: `esp_id`, `nombre_normalizado` | `especialidades._id`, `.nombre` | `(:Especialidad {id, nombre})` |
| `especialidades`: `sinonimos`, `area_referencia` | `especialidades.sinonimos`, `.area_referencia` | — |
| `oferta_hospital`: todas salvo `notas` | `centros.oferta[]` (con `area`) | `(:Hospital)-[:OFRECE {area, evidencia, fuente, fecha}]->(:Especialidad)` |
| `oferta_cep`: todas salvo `notas` | `centros.oferta[]` (con `tipo_evidencia`) | `(:CentroEspecialidades)-[:OFRECE {evidencia, fuente, fecha}]->(:Especialidad)` |
| `municipios` | `municipios._id`, `.nombre` | `(:Municipio {cod_ine, nombre})` |
| `distritos_madrid` | `municipios.distritos[]` (dentro de Madrid) | `(:Distrito {id, cod, nombre})-[:PERTENECE_A]->(:Municipio)` |
