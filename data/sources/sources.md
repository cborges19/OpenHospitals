# Data provenance

> Every value in `data/` was taken from public sources of Spanish regional and national institutions: the regional government of Madrid (*Comunidad de Madrid*), Madrid City Council (*Ayuntamiento de Madrid*), and Spain's National Statistics Institute (*INE*). The sources are published **in Spanish**, so the data keeps its original Spanish wording: names of hospitals, centres, specialties, municipalities and districts, as well as CSV columns, MongoDB fields and Neo4j labels. Only the code and this documentation are in English.

For each CSV file in `data/`, this document records **which link each piece of data comes from** and **what was decided by hand**.
All data was copied by hand from the official sources: there are no automatic downloads or scraping. Links and offers have their source link (`fuente_url`) and the date it was checked (`fecha_consulta`) in every row. The sources of the other files are in sections 2 and 3.
Last review of the sources: 21/12/2026.

**Flow:** `data/*.csv` (by hand) → `python3 src/prepare_data.py` → `import_files/` (what is imported into MongoDB and Neo4j).

Contents:
0. [Context: the Spanish public health system in Madrid](#0-context-the-spanish-public-health-system-in-madrid)
1. [The sources (what F01, F02… mean)](#1-the-sources)
2. [Where each CSV comes from](#2-where-each-csv-comes-from)
3. [Specific links for each centre](#3-specific-links-for-each-centre)
4. [Discrepancies and decisions made by hand](#4-discrepancies-and-decisions-made-by-hand)
5. [Which column is loaded where](#5-which-column-is-loaded-where)

---

## 0. Context: the Spanish public health system in Madrid

The data describes **public hospitals and specialty centres in the Community of Madrid (Spain)**. These Spanish terms appear throughout the data:

| Spanish term | Meaning |
|---|---|
| **Comunidad de Madrid** | The regional government of Madrid, one of Spain's 17 autonomous communities. It runs public healthcare in the region and publishes most of the sources |
| **SERMAS** (*Servicio Madrileño de Salud*) | Madrid's regional public health service. Only SERMAS hospitals are included |
| **CEP** (*Centro de Especialidades Periférico*) | Outpatient specialty centre that depends administratively on a hospital |
| **CIDT** (*Centro Integral de Diagnóstico y Tratamiento*) | Diagnosis and treatment centre; it plays the same role as a CEP |
| **REGCESS** / `regcess_id` | Official register of healthcare centres, services and establishments. Each centre has a registration number (e.g. `CH0023`) |
| **Municipio** / `cod_ine` | Municipality, identified by its 5-digit code from Spain's National Statistics Institute (INE) |
| **Distrito** | One of the 21 districts of the city of Madrid |
| **Área médica / quirúrgica** | Medical / surgical area, as each hospital publishes its services |
| **Consejería de Sanidad** | Madrid's regional health department, which authorises the services of each centre |

---

## 1. The sources

**F01, F02…** are labels we made up (F = *fuente*, source) to avoid repeating full URLs. The full list, with the CSV where each source is used, is in [`fuentes.csv`](fuentes.csv). Only sources that were actually used are listed. **All of them are Spanish public institutions.**

| Code | What it is | Publisher (Spain) | Link |
|---|---|---|---|
| F01 | Register of healthcare centres (CSV) | Comunidad de Madrid | https://datos.comunidad.madrid/dataset/d8a0a444-adf5-4c04-8999-0eac3de52cb7/resource/2948b4da-8b39-42b7-b667-779a5284f39d/download/centros_servicios_establecimientos_sanitarios.csv |
| F02 | SERMAS hospital network | Comunidad de Madrid | https://www.comunidad.madrid/salud/hospitales-red-servicio-madrileno-salud |
| F03 | Page of each hospital | Comunidad de Madrid | `https://www.comunidad.madrid/centros/<hospital>` (see [section 3](#3-specific-links-for-each-centre)) |
| F04 | Page of each specialty centre | Comunidad de Madrid | `https://www.comunidad.madrid/centros/<centre>` (see section 3) |
| F05 | Medical services of each hospital | Comunidad de Madrid | `https://www.comunidad.madrid/hospital/<hospital>/profesionales/servicios-medicos` |
| F06 | Surgical services of each hospital | Comunidad de Madrid | `https://www.comunidad.madrid/hospital/<hospital>/profesionales/servicios-quirurgicos` |
| F07 | General list of hospital services (when there are no separate F05/F06 pages) | Comunidad de Madrid | e.g. https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios |
| F08 | Municipality codes | INE (National Statistics Institute of Spain) | https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx |
| F09 | Districts of Madrid (names and map) | Ayuntamiento de Madrid (Madrid City Council) | https://datos.madrid.es/dataset/300497-0-distritos-municipales-madrid |

---

## 2. Where each CSV comes from

All CSV files in `data/` were made **by hand**: the source link was opened and the value copied. The **Notes** column records what each value was cross-checked against and the discrepancies found.

| CSV | Data | Source link | Notes |
|---|---|---|---|
| `hospitales.csv` | Official name | F03, hospital page | All 6 match F03 |
| | Address and postcode | F03 and F01 | Príncipe de Asturias: F01 and F03 differ (section 4) |
| | Registration number (`regcess_id`) | F01, searched by address (F01 has no names). For 12 de Octubre, the [REGCESS search of Spain's Ministry of Health](https://regcess.mscbs.es/regcessWeb/) | 6 of 6. 12 de Octubre (CH0023) appears in F01 under its administrative address (Glorieta de Málaga 11) |
| | Municipality (`cod_ine`) | F08 (INE) | |
| | District | F09 (F03 does not give it for hospitals) | Checked against the F09 district map |
| | Hospital website (`codigo_web`) | Part of the F05/F06 URL | |
| `centros_especialidades.csv` | Official name | F04, centre page | All 10 match F04 |
| | Address and postcode | F04 and F01 | Villaverde Cruce corrected to 28021. José Marvá pending (section 4) |
| | Registration number | F01, searched by address | 8 of 10. Villaverde Cruce and Coronel de Palma do not appear |
| | Municipality | F04 + F08 | |
| | District | F04 (text) + F09 (map) | The 7 in Madrid match the map. Avda. Portugal: F04 says Moncloa, the map says Latina |
| `vinculaciones.csv` | Which centre depends on which hospital | F03, "centros dependientes" section of the hospital page | All 10 appear in F03 |
| `especialidades.csv` | Normalised name | Chosen by us: one common name for each specialty among those the hospitals publish | — |
| | Synonyms | Names as each hospital writes them in F05/F06/F07 and F01 | The script fails if two specialties are spelled the same |
| `oferta_hospital.csv` | Specialty and area (medical/surgical) of each hospital | F05/F06 (4 hospitals), F07 (Móstoles) and La Paz's general page | 5 hospitals publish the area. La Paz does not split it (section 4) |
| `oferta_cep.csv` | Specialties of each specialty centre | F01: `oferta_asistecial` column of each centre's record | 103 rows in 8 centres. Modesto Lafuente (section 4) |
| `municipios.csv` | Code and name of the 5 municipalities | F08 | Match INE's `diccionario26.xlsx` |
| `distritos_madrid.csv` | Code and name of the 21 districts | F09 | Match (only the spacing in "Fuencarral - El Pardo" differs) |

---

## 3. Specific links for each centre

### Hospitals
| Hospital | Page (F03): name, address and dependent centres | Specialties: medical area | Specialties: surgical area |
|---|---|---|---|
| 12 de Octubre | https://www.comunidad.madrid/centros/hospital-universitario-12-octubre | https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos |
| Clínico San Carlos | https://www.comunidad.madrid/centros/hospital-clinico-san-carlos | https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos |
| La Paz | https://www.comunidad.madrid/centros/hospital-universitario-paz | https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia (a single list, **areas not separated**) | (does not exist) |
| Móstoles | https://www.comunidad.madrid/centros/hospital-universitario-mostoles | https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios ("Servicios Médicos" section) | same page, "Servicios Quirúrgicos" section |
| Príncipe de Asturias | https://www.comunidad.madrid/centros/hospital-universitario-principe-asturias | https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos |
| Getafe | https://www.comunidad.madrid/centros/hospital-universitario-getafe | https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos | https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos |

### Specialty centres
| Centre | Page (F04): name, address, municipality and district | Parent hospital (according to F03) |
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

## 4. Discrepancies and decisions made by hand

| Topic | What happens | What is in `data/` | To do |
|---|---|---|---|
| **La Paz: areas** | Its website lists its 32 services without separating medical and surgical | 9 medical and 8 surgical, by group criterion | **Justify it in the report**: elsewhere the area is the one each hospital publishes |
| Modesto Lafuente: private record | Its F01 record (CS19409, 4 m from the centre) is listed as "Privado No Benéfico" (private, for-profit), although the CEP is public | Its 14 specialties in `oferta_cep.csv` | Check that the record belongs to the CEP. If not, remove those 14 rows |
| José Marvá: postcode | F04 says 28020. F01 (record CS8138, a *consultorio*, i.e. clinic) says 28039 | 28039 | Decide, and check that CS8138 really is the CEP |
| José Marvá: two F01 records | F01 has two records at Bravo Murillo 317: CS8138 (*consultorio*) and CS15826 (*centro de salud*, primary care centre) | CS8138 | Check it together with the postcode |
| Orcasitas: shared address | The primary care centre CS8545 has the same address | CS21295, the record listed as "Centro Polivalente" | — |
| Móstoles: another hospital | F01 also has CH0105 (C/ Gladiolo), which is a different hospital in Móstoles | CH0105 is not used | — |
| Príncipe de Asturias: address | F01: Ctra. de Meco s/n, 28805. F03: Ctra. Alcalá-Meco s/n, 28802 | The F01 one | Document it |
| Avda. Portugal: district | F04 says Moncloa, but its location (Avda. de Portugal 155) falls in Latina according to the F09 district map | Latina | Document it |
| Villaverde Cruce: postcode | The previous commit had 28041. F04 says 28021 | **Corrected to 28021** | — |
| No registration number in F01 | Villaverde Cruce (no public centre within 290 m) and Coronel de Palma (only the primary care centre CS9626 is 12 m away) | Empty. That is why these 2 centres have no offer | Document it |
| Unusual ownership in F01 | Carabanchel Alto (state), Modesto Lafuente (private, for-profit) and Avda. Portugal (another regional body) | — | Check that the record belongs to the CEP and not to another centre at the same address |

### Why the CEP offer comes from the F01 register

A CEP may only include specialties verified as offered **at the centre itself**: being linked to a hospital is not enough.

- The CEP pages on comunidad.madrid (F04) do **not** say which specialties they provide.
- The official register of healthcare centres of the Comunidad de Madrid (F01) does. For each centre, identified by its registration number, it lists the **healthcare services authorised by the regional health department (Consejería de Sanidad)**. This is information about the centre itself, not inherited from the hospital.
- So `oferta_cep.csv` takes from F01 the catalogue specialties authorised in each CEP's record, with `tipo_evidencia = registro_F01_oferta_autorizada`.
- **Limitation, for the report:** "authorised" means the centre is allowed to provide the service, not that a clinic is open today. Also, the record has to be found by address, because F01 has no names. It was not found for 2 centres (they have no offer) and is doubtful for one (Modesto Lafuente).
- In Neo4j this is distinguished in the `OFRECE` relationship: hospitals have `area` and `evidencia = servicio_publicado_hospital`; CEPs have no area and `evidencia = registro_F01_oferta_autorizada`.

---

## 5. Which column is loaded where

Anything not in this table **is not loaded** into any database.

| CSV and column | MongoDB | Neo4j |
|---|---|---|
| `hospitales` / `centros_especialidades`: `hosp_id` / `cep_id` | `centros._id` | `(:Centro {id})` |
| `nombre_oficial` | `centros.nombre` | `.nombre` |
| `regcess_id` | `centros.regcess_id` and `centros.fuentes[]` | `.regcess_id` |
| `slug_centros` | `centros.slug` and the link in `centros.fuentes[].url` | — |
| `codigo_web` (hospitals only) | `centros.web` | — |
| `cod_ine` | `centros.ubicacion.cod_ine` and `.municipio` | `-[:UBICADO_EN]->(:Municipio)` |
| `cod_distrito` (Madrid only) | `centros.ubicacion.distrito` | `-[:EN_DISTRITO]->(:Distrito)` |
| `direccion`, `cp` | `centros.ubicacion.direccion`, `.cp` | — |
| `fecha_consulta` | `centros.fuentes[].fecha` | — |
| `verificado` | `centros.estado_verificacion` | — |
| `vinculaciones`: all | `centros.hospitales_vinculados[]` (in the CEP) | `(:CentroEspecialidades)-[:VINCULADO_A {tipo, fuente, fecha}]->(:Hospital)` |
| `especialidades`: `esp_id`, `nombre_normalizado` | `especialidades._id`, `.nombre` | `(:Especialidad {id, nombre})` |
| `especialidades`: `sinonimos`, `area_referencia` | `especialidades.sinonimos`, `.area_referencia` | — |
| `oferta_hospital`: all | `centros.oferta[]` (with `area`) | `(:Hospital)-[:OFRECE {area, evidencia, fuente, fecha}]->(:Especialidad)` |
| `oferta_cep`: all | `centros.oferta[]` (with `tipo_evidencia`) | `(:CentroEspecialidades)-[:OFRECE {evidencia, fuente, fecha}]->(:Especialidad)` |
| `municipios` | `municipios._id`, `.nombre` | `(:Municipio {cod_ine, nombre})` |
| `distritos_madrid` | `municipios.distritos[]` (inside Madrid) | `(:Distrito {id, cod, nombre})-[:PERTENECE_A]->(:Municipio)` |
