// Connection queries: paths between centres through shared specialties or links.
// Run in Aura (Studio -> Query) or Neo4j Browser after loading the data.

// 1. Comparison of two hospitals: shared specialties and those only one of them offers.
// A specialty collected from two hospitals is shared; from one, it is exclusive.
MATCH (h:Hospital)-[:OFRECE]->(e:Especialidad)
WHERE h.id IN ["HOSP_CSC", "HOSP_GETAFE"]
WITH e, collect(h.nombre) AS hospitales
WITH e, CASE WHEN size(hospitales) = 2 THEN "Comunes" ELSE "Solo en " + hospitales[0] END AS grupo
RETURN grupo, count(e) AS total, collect(e.nombre) AS especialidades
ORDER BY total DESC, grupo;

// 2. Chain between two hospitals through shared specialties: hospital -> specialty <- hospital.
// It shows that their offers coincide, not a physical route or a patient referral.
MATCH p = (h1:Hospital {id: "HOSP_CSC"})-[:OFRECE]->(e:Especialidad)<-[:OFRECE]-(h2:Hospital {id: "HOSP_GETAFE"})
RETURN p;

// 3. Shortest path between two centres, using location, administrative links and offer.
MATCH (a:Centro {id: "CEP_VILLAVERDE_CRUCE"}), (b:Centro {id: "CEP_CORONEL_PALMA"})
MATCH p = shortestPath((a)-[:VINCULADO_A|OFRECE|UBICADO_EN|EN_DISTRITO*..6]-(b))
RETURN length(p) AS longitud,
       [n IN nodes(p) | n.nombre] AS nodos,
       [r IN relationships(p) | type(r)] AS relaciones;

// 4. Case without a valid path: only administrative links (VINCULADO_A) are allowed.
// Getafe has no linked centres. OPTIONAL MATCH returns a message instead of no rows.
MATCH (a:Centro {id: "HOSP_GETAFE"}), (b:Centro {id: "HOSP_12OCT"})
OPTIONAL MATCH p = shortestPath((a)-[:VINCULADO_A*..6]-(b))
RETURN a.nombre AS origen, b.nombre AS destino,
CASE WHEN p IS NULL THEN "Sin camino" ELSE "Longitud " + toString(length(p)) END AS resultado;
