  // Carga de nodos y relaciones (ejecutar despues de 01_restricciones.cypher)

// Municipios
:param rows => [
  {cod_ine: "28005", nombre: "Alcalá de Henares"},
  {cod_ine: "28045", nombre: "Colmenar Viejo"},
  {cod_ine: "28065", nombre: "Getafe"},
  {cod_ine: "28079", nombre: "Madrid"},
  {cod_ine: "28092", nombre: "Móstoles"}
];
UNWIND $rows AS r
MERGE (m:Municipio {cod_ine: r.cod_ine})
SET m.nombre = r.nombre;

// Distritos
:param rows => [
  {id: "28079-01", cod: "01", nombre: "Centro", cod_ine: "28079"},
  {id: "28079-02", cod: "02", nombre: "Arganzuela", cod_ine: "28079"},
  {id: "28079-03", cod: "03", nombre: "Retiro", cod_ine: "28079"},
  {id: "28079-04", cod: "04", nombre: "Salamanca", cod_ine: "28079"},
  {id: "28079-05", cod: "05", nombre: "Chamartín", cod_ine: "28079"},
  {id: "28079-06", cod: "06", nombre: "Tetuán", cod_ine: "28079"},
  {id: "28079-07", cod: "07", nombre: "Chamberí", cod_ine: "28079"},
  {id: "28079-08", cod: "08", nombre: "Fuencarral-El Pardo", cod_ine: "28079"},
  {id: "28079-09", cod: "09", nombre: "Moncloa-Aravaca", cod_ine: "28079"},
  {id: "28079-10", cod: "10", nombre: "Latina", cod_ine: "28079"},
  {id: "28079-11", cod: "11", nombre: "Carabanchel", cod_ine: "28079"},
  {id: "28079-12", cod: "12", nombre: "Usera", cod_ine: "28079"},
  {id: "28079-13", cod: "13", nombre: "Puente de Vallecas", cod_ine: "28079"},
  {id: "28079-14", cod: "14", nombre: "Moratalaz", cod_ine: "28079"},
  {id: "28079-15", cod: "15", nombre: "Ciudad Lineal", cod_ine: "28079"},
  {id: "28079-16", cod: "16", nombre: "Hortaleza", cod_ine: "28079"},
  {id: "28079-17", cod: "17", nombre: "Villaverde", cod_ine: "28079"},
  {id: "28079-18", cod: "18", nombre: "Villa de Vallecas", cod_ine: "28079"},
  {id: "28079-19", cod: "19", nombre: "Vicálvaro", cod_ine: "28079"},
  {id: "28079-20", cod: "20", nombre: "San Blas-Canillejas", cod_ine: "28079"},
  {id: "28079-21", cod: "21", nombre: "Barajas", cod_ine: "28079"}
];
UNWIND $rows AS r
MERGE (d:Distrito {id: r.id})
SET d.cod = r.cod, d.nombre = r.nombre
WITH d, r
MATCH (m:Municipio {cod_ine: r.cod_ine})
MERGE (d)-[:PERTENECE_A]->(m);

// Hospitales
:param rows => [
  {id: "HOSP_12OCT", nombre: "Hospital Universitario 12 de Octubre", regcess_id: "", slug: "hospital-universitario-12-octubre"},
  {id: "HOSP_CSC", nombre: "Hospital Clínico San Carlos", regcess_id: "CH0053", slug: "hospital-clinico-san-carlos"},
  {id: "HOSP_LAPAZ", nombre: "Hospital Universitario La Paz", regcess_id: "CH0041", slug: "hospital-universitario-paz"},
  {id: "HOSP_MOSTOLES", nombre: "Hospital Universitario de Móstoles", regcess_id: "CH0032", slug: "hospital-universitario-mostoles"},
  {id: "HOSP_PASTURIAS", nombre: "Hospital Universitario Príncipe de Asturias", regcess_id: "CH0044", slug: "hospital-universitario-principe-asturias"},
  {id: "HOSP_GETAFE", nombre: "Hospital Universitario de Getafe", regcess_id: "CH0075", slug: "hospital-universitario-getafe"}
];
UNWIND $rows AS r
MERGE (h:Centro:Hospital {id: r.id})
SET h.nombre = r.nombre,
    h.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END,
    h.slug = r.slug;

// Centros de especialidades
:param rows => [
  {id: "CEP_CARABANCHEL_ALTO", nombre: "Centro de Especialidades Periférico Carabanchel Alto", regcess_id: "CS19284", slug: "centro-especialidades-periferico-carabanchel-alto"},
  {id: "CEP_VILLAVERDE_CRUCE", nombre: "Centro de Especialidades Periférico Villaverde Cruce", regcess_id: "", slug: "centro-especialidades-periferico-villaverde-cruce"},
  {id: "CEP_ORCASITAS", nombre: "Centro de Especialidades Periférico Orcasitas", regcess_id: "CS21295", slug: "centro-especialidades-periferico-orcasitas"},
  {id: "CEP_MODESTO_LAFUENTE", nombre: "Centro de Especialidades Periférico Modesto Lafuente", regcess_id: "CS19409", slug: "centro-especialidades-periferico-modesto-lafuente"},
  {id: "CEP_AVDA_PORTUGAL", nombre: "Centro de Especialidades Periférico Avenida de Portugal", regcess_id: "CS20232", slug: "centro-especialidades-periferico-avenida-portugal"},
  {id: "CEP_JOSE_MARVA", nombre: "Centro de Especialidades Periférico José Marvá", regcess_id: "CS8138", slug: "centro-especialidades-periferico-jose-marva"},
  {id: "CEP_PENA_GRANDE", nombre: "Centro de Especialidades Periférico Peña Grande", regcess_id: "CS8141", slug: "centro-especialidades-periferico-pena-grande"},
  {id: "CEP_COLMENAR_SUR", nombre: "Centro de Especialidades Periférico Colmenar Viejo Sur", regcess_id: "CS8713", slug: "centro-especialidades-periferico-colmenar-viejo-sur"},
  {id: "CEP_CORONEL_PALMA", nombre: "Centro de Especialidades Periférico Coronel de Palma", regcess_id: "", slug: "centro-especialidades-periferico-coronel-palma"},
  {id: "CIDT_FRANCISCO_DIAZ", nombre: "Centro Integral de Diagnóstico y Tratamiento Francisco Díaz", regcess_id: "CS8914", slug: "centro-integral-diagnostico-tratamiento-francisco-diaz"}
];
UNWIND $rows AS r
MERGE (c:Centro:CentroEspecialidades {id: r.id})
SET c.nombre = r.nombre,
    c.regcess_id = CASE r.regcess_id WHEN '' THEN null ELSE r.regcess_id END,
    c.slug = r.slug;

// Especialidades
:param rows => [
  {id: "ESP_ALERGOLOGIA", nombre: "Alergología"},
  {id: "ESP_APARATO_DIGESTIVO", nombre: "Aparato Digestivo"},
  {id: "ESP_CARDIOLOGIA", nombre: "Cardiología"},
  {id: "ESP_ENDOCRINOLOGIA", nombre: "Endocrinología y Nutrición"},
  {id: "ESP_MEDICINA_INTERNA", nombre: "Medicina Interna"},
  {id: "ESP_NEFROLOGIA", nombre: "Nefrología"},
  {id: "ESP_NEUMOLOGIA", nombre: "Neumología"},
  {id: "ESP_NEUROLOGIA", nombre: "Neurología"},
  {id: "ESP_REUMATOLOGIA", nombre: "Reumatología"},
  {id: "ESP_DERMATOLOGIA", nombre: "Dermatología Médico-Quirúrgica y Venereología"},
  {id: "ESP_CIRUGIA_GENERAL", nombre: "Cirugía General y del Aparato Digestivo"},
  {id: "ESP_TRAUMATOLOGIA", nombre: "Cirugía Ortopédica y Traumatología"},
  {id: "ESP_UROLOGIA", nombre: "Urología"},
  {id: "ESP_OFTALMOLOGIA", nombre: "Oftalmología"},
  {id: "ESP_ORL", nombre: "Otorrinolaringología"},
  {id: "ESP_NEUROCIRUGIA", nombre: "Neurocirugía"},
  {id: "ESP_ANGIOLOGIA", nombre: "Angiología y Cirugía Vascular"},
  {id: "ESP_CIRUGIA_PLASTICA", nombre: "Cirugía Plástica Estética y Reparadora"},
  {id: "ESP_GINECOLOGIA", nombre: "Obstetricia y Ginecología"}
];
UNWIND $rows AS r
MERGE (e:Especialidad {id: r.id})
SET e.nombre = r.nombre;

// Ubicacion en municipio
:param rows => [
  {centro_id: "HOSP_12OCT", cod_ine: "28079", distrito_id: "28079-12"},
  {centro_id: "HOSP_CSC", cod_ine: "28079", distrito_id: "28079-09"},
  {centro_id: "HOSP_LAPAZ", cod_ine: "28079", distrito_id: "28079-08"},
  {centro_id: "HOSP_MOSTOLES", cod_ine: "28092", distrito_id: ""},
  {centro_id: "HOSP_PASTURIAS", cod_ine: "28005", distrito_id: ""},
  {centro_id: "HOSP_GETAFE", cod_ine: "28065", distrito_id: ""},
  {centro_id: "CEP_CARABANCHEL_ALTO", cod_ine: "28079", distrito_id: "28079-11"},
  {centro_id: "CEP_VILLAVERDE_CRUCE", cod_ine: "28079", distrito_id: "28079-17"},
  {centro_id: "CEP_ORCASITAS", cod_ine: "28079", distrito_id: "28079-12"},
  {centro_id: "CEP_MODESTO_LAFUENTE", cod_ine: "28079", distrito_id: "28079-07"},
  {centro_id: "CEP_AVDA_PORTUGAL", cod_ine: "28079", distrito_id: "28079-10"},
  {centro_id: "CEP_JOSE_MARVA", cod_ine: "28079", distrito_id: "28079-06"},
  {centro_id: "CEP_PENA_GRANDE", cod_ine: "28079", distrito_id: "28079-08"},
  {centro_id: "CEP_COLMENAR_SUR", cod_ine: "28045", distrito_id: ""},
  {centro_id: "CEP_CORONEL_PALMA", cod_ine: "28092", distrito_id: ""},
  {centro_id: "CIDT_FRANCISCO_DIAZ", cod_ine: "28005", distrito_id: ""}
];
UNWIND $rows AS r
MATCH (c:Centro {id: r.centro_id})
MATCH (m:Municipio {cod_ine: r.cod_ine})
MERGE (c)-[:UBICADO_EN]->(m);

// Ubicacion en distrito
:param rows => [
  {centro_id: "HOSP_12OCT", cod_ine: "28079", distrito_id: "28079-12"},
  {centro_id: "HOSP_CSC", cod_ine: "28079", distrito_id: "28079-09"},
  {centro_id: "HOSP_LAPAZ", cod_ine: "28079", distrito_id: "28079-08"},
  {centro_id: "HOSP_MOSTOLES", cod_ine: "28092", distrito_id: ""},
  {centro_id: "HOSP_PASTURIAS", cod_ine: "28005", distrito_id: ""},
  {centro_id: "HOSP_GETAFE", cod_ine: "28065", distrito_id: ""},
  {centro_id: "CEP_CARABANCHEL_ALTO", cod_ine: "28079", distrito_id: "28079-11"},
  {centro_id: "CEP_VILLAVERDE_CRUCE", cod_ine: "28079", distrito_id: "28079-17"},
  {centro_id: "CEP_ORCASITAS", cod_ine: "28079", distrito_id: "28079-12"},
  {centro_id: "CEP_MODESTO_LAFUENTE", cod_ine: "28079", distrito_id: "28079-07"},
  {centro_id: "CEP_AVDA_PORTUGAL", cod_ine: "28079", distrito_id: "28079-10"},
  {centro_id: "CEP_JOSE_MARVA", cod_ine: "28079", distrito_id: "28079-06"},
  {centro_id: "CEP_PENA_GRANDE", cod_ine: "28079", distrito_id: "28079-08"},
  {centro_id: "CEP_COLMENAR_SUR", cod_ine: "28045", distrito_id: ""},
  {centro_id: "CEP_CORONEL_PALMA", cod_ine: "28092", distrito_id: ""},
  {centro_id: "CIDT_FRANCISCO_DIAZ", cod_ine: "28005", distrito_id: ""}
];
UNWIND [x IN $rows WHERE x.distrito_id <> ''] AS r
MATCH (c:Centro {id: r.centro_id})
MATCH (d:Distrito {id: r.distrito_id})
MERGE (c)-[:EN_DISTRITO]->(d);

// Vinculacion CEP -> hospital
:param rows => [
  {cep_id: "CEP_CARABANCHEL_ALTO", hosp_id: "HOSP_12OCT", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-12-octubre", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_VILLAVERDE_CRUCE", hosp_id: "HOSP_12OCT", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-12-octubre", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_ORCASITAS", hosp_id: "HOSP_12OCT", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-12-octubre", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_MODESTO_LAFUENTE", hosp_id: "HOSP_CSC", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-clinico-san-carlos", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_AVDA_PORTUGAL", hosp_id: "HOSP_CSC", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-clinico-san-carlos", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_JOSE_MARVA", hosp_id: "HOSP_LAPAZ", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-paz", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_PENA_GRANDE", hosp_id: "HOSP_LAPAZ", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-paz", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_COLMENAR_SUR", hosp_id: "HOSP_LAPAZ", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-paz", fecha_consulta: "2026-12-14"},
  {cep_id: "CEP_CORONEL_PALMA", hosp_id: "HOSP_MOSTOLES", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-mostoles", fecha_consulta: "2026-12-14"},
  {cep_id: "CIDT_FRANCISCO_DIAZ", hosp_id: "HOSP_PASTURIAS", tipo_vinculo: "centro_dependiente", fuente_url: "https://www.comunidad.madrid/centros/hospital-universitario-principe-asturias", fecha_consulta: "2026-12-14"}
];
UNWIND $rows AS r
MATCH (c:CentroEspecialidades {id: r.cep_id})
MATCH (h:Hospital {id: r.hosp_id})
MERGE (c)-[v:VINCULADO_A]->(h)
SET v.tipo = r.tipo_vinculo, v.fuente = r.fuente_url, v.fecha = r.fecha_consulta;

// Oferta asistencial
:param rows => [
  {centro_id: "HOSP_12OCT", esp_id: "ESP_ALERGOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_APARATO_DIGESTIVO", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_CARDIOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_ENDOCRINOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_MEDICINA_INTERNA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_NEFROLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_NEUMOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_REUMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-medicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_ANGIOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_CIRUGIA_GENERAL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_CIRUGIA_PLASTICA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_DERMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_NEUROCIRUGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_OFTALMOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_ORL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_TRAUMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_12OCT", esp_id: "ESP_UROLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/12octubre/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-14"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_ALERGOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_APARATO_DIGESTIVO", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_CARDIOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_DERMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_ENDOCRINOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_MEDICINA_INTERNA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_NEFROLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_NEUMOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_REUMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_CIRUGIA_GENERAL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_CIRUGIA_PLASTICA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_ANGIOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_OFTALMOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_ORL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_TRAUMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_PASTURIAS", esp_id: "ESP_UROLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/principeasturias/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_ALERGOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_APARATO_DIGESTIVO", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_CARDIOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_DERMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_ENDOCRINOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_MEDICINA_INTERNA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_NEFROLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_NEUMOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_REUMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_CIRUGIA_GENERAL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_TRAUMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_CIRUGIA_PLASTICA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_NEUROCIRUGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_OFTALMOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_ORL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_GETAFE", esp_id: "ESP_UROLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/getafe/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_APARATO_DIGESTIVO", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_CARDIOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_ENDOCRINOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_MEDICINA_INTERNA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_NEUMOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_REUMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_CIRUGIA_GENERAL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_TRAUMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_DERMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_OFTALMOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_ORL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_MOSTOLES", esp_id: "ESP_UROLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/mostoles/profesionales/cartera-servicios", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_ALERGOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_APARATO_DIGESTIVO", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_CARDIOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_DERMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_ENDOCRINOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_MEDICINA_INTERNA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_NEFROLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_NEUMOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_REUMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_ANGIOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_CIRUGIA_GENERAL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_CIRUGIA_PLASTICA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_NEUROCIRUGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_OFTALMOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_ORL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_TRAUMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_LAPAZ", esp_id: "ESP_UROLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/lapaz/profesionales/hospital-general-traumatologia", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_APARATO_DIGESTIVO", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_CARDIOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_ENDOCRINOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_MEDICINA_INTERNA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_NEFROLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_NEUMOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_REUMATOLOGIA", area: "medica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-medicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_ANGIOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_CIRUGIA_GENERAL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_CIRUGIA_PLASTICA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_DERMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_NEUROCIRUGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_OFTALMOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_ORL", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_TRAUMATOLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"},
  {centro_id: "HOSP_CSC", esp_id: "ESP_UROLOGIA", area: "quirurgica", tipo_evidencia: "servicio_publicado_hospital", fuente_url: "https://www.comunidad.madrid/hospital/clinicosancarlos/profesionales/servicios-quirurgicos", fecha_consulta: "2026-12-17"}
];
UNWIND $rows AS r
MATCH (c:Centro {id: r.centro_id})
MATCH (e:Especialidad {id: r.esp_id})
MERGE (c)-[o:OFRECE]->(e)
SET o.area = CASE r.area WHEN '' THEN null ELSE r.area END,
    o.evidencia = r.tipo_evidencia,
    o.fuente = r.fuente_url,
    o.fecha = r.fecha_consulta;
