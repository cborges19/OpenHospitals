// Nodes and relationships, with the parameters in parametros.cypher. It can be run again without duplicates.

// Municipalities
UNWIND $municipios AS m
MERGE (x:Municipio {cod_ine: m.cod_ine})
SET x.nombre = m.nombre;

// Madrid districts
UNWIND $distritos AS d
MATCH (m:Municipio {cod_ine: '28079'})
MERGE (x:Distrito {id: d.id})
SET x.cod = d.cod, x.nombre = d.nombre
MERGE (x)-[:PERTENECE_A]->(m);

// Specialties
UNWIND $especialidades AS e
MERGE (x:Especialidad {id: e.id})
SET x.nombre = e.nombre;

// Hospitals
UNWIND $hospitales AS h
MERGE (x:Centro:Hospital {id: h.id})
SET x.nombre = h.nombre, x.regcess_id = h.regcess_id;

// Specialty centres (CEP)
UNWIND $ceps AS c
MERGE (x:Centro:CentroEspecialidades {id: c.id})
SET x.nombre = c.nombre, x.regcess_id = c.regcess_id;

// Municipality of each centre
UNWIND $hospitales + $ceps AS c
MATCH (x:Centro {id: c.id})
MATCH (m:Municipio {cod_ine: c.cod_ine})
MERGE (x)-[:UBICADO_EN]->(m);

// District of the centres in Madrid
UNWIND $hospitales + $ceps AS c
WITH c WHERE c.distrito IS NOT NULL
MATCH (x:Centro {id: c.id})
MATCH (d:Distrito {id: c.distrito})
MERGE (x)-[:EN_DISTRITO]->(d);

// Administrative links
UNWIND $vinculaciones AS v
MATCH (c:CentroEspecialidades {id: v.cep})
MATCH (h:Hospital {id: v.hosp})
MERGE (c)-[r:VINCULADO_A]->(h)
SET r.tipo = v.tipo, r.fuente = v.fuente, r.fecha = v.fecha;

// Hospital offer, with its medical or surgical area
UNWIND $oferta_hospital AS o
MATCH (c:Hospital {id: o.centro})
MATCH (e:Especialidad {id: o.esp})
MERGE (c)-[r:OFRECE]->(e)
SET r.area = o.area, r.evidencia = 'servicio_publicado_hospital', r.fuente = o.fuente, r.fecha = o.fecha;

// Specialty centre offer, which has no area
UNWIND $oferta_cep AS o
MATCH (c:CentroEspecialidades {id: o.centro})
MATCH (e:Especialidad {id: o.esp})
MERGE (c)-[r:OFRECE]->(e)
SET r.evidencia = o.evidencia, r.fuente = o.fuente, r.fecha = o.fecha;
