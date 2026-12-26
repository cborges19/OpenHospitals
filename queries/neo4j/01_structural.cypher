// Structural queries on the graph (centres, municipalities, districts and links).
// Run in Aura (Studio -> Query) or Neo4j Browser after loading the data.
// Each query: what it answers, the query, and a short comment on the result.

// 1. Specialty centres linked to each hospital, with their municipality.
MATCH (h:Hospital)
OPTIONAL MATCH (h)<-[:VINCULADO_A]-(c:CentroEspecialidades)-[:UBICADO_EN]->(m:Municipio)
RETURN h.nombre AS hospital, c.nombre AS centro, m.nombre AS municipio
ORDER BY hospital, centro;

// 2. Hospitals and specialty centres of a given municipality.
MATCH (c:Centro)-[:UBICADO_EN]->(m:Municipio {nombre: "Madrid"})
RETURN CASE WHEN c:Hospital THEN "Hospital" ELSE "Centro de especialidades" END AS tipo, c.nombre AS centro
ORDER BY tipo, centro;

// 3. Hospitals whose linked centres are in more than one district of Madrid.
MATCH (h:Hospital)<-[:VINCULADO_A]-(c:CentroEspecialidades)-[:EN_DISTRITO]->(d:Distrito)
WITH h, count(DISTINCT d) AS num_distritos, collect(DISTINCT d.nombre) AS distritos
WHERE num_distritos > 1
RETURN h.nombre AS hospital, num_distritos, distritos
ORDER BY num_distritos DESC, hospital;
