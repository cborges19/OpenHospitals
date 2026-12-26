// Queries on the medical and surgical areas (OFRECE relationships with the area property).
// Run in Aura (Studio -> Query) or Neo4j Browser after loading the data.

// 1a. Hospitals that publish a given specialty in the medical area.
MATCH (h:Hospital)-[o:OFRECE {area: "medica"}]->(e:Especialidad {id: "ESP_DERMATOLOGIA"})
RETURN e.nombre AS especialidad, o.area AS area, h.nombre AS hospital
ORDER BY hospital;

// 1b. Hospitals that publish the same specialty in the surgical area.
MATCH (h:Hospital)-[o:OFRECE {area: "quirurgica"}]->(e:Especialidad {id: "ESP_DERMATOLOGIA"})
RETURN e.nombre AS especialidad, o.area AS area, h.nombre AS hospital
ORDER BY hospital;

// 2. Specialties offered in two or more hospitals, and which hospitals they are.
MATCH (h:Hospital)-[:OFRECE]->(e:Especialidad)
WITH e, count(DISTINCT h) AS num_hospitales, collect(DISTINCT h.nombre) AS hospitales
WHERE num_hospitales >= 2
RETURN e.nombre AS especialidad, num_hospitales, hospitales
ORDER BY num_hospitales DESC, especialidad;

// 3. Pairs of hospitals that share at least one medical and one surgical specialty.
// h1.id < h2.id avoids repeated pairs. A specialty only counts if both publish it in the same area.
MATCH (h1:Hospital)-[o1:OFRECE]->(e:Especialidad)<-[o2:OFRECE]-(h2:Hospital)
WHERE h1.id < h2.id AND o1.area = o2.area
WITH h1, h2,
     sum(CASE WHEN o1.area = "medica" THEN 1 ELSE 0 END) AS medicas,
     sum(CASE WHEN o1.area = "quirurgica" THEN 1 ELSE 0 END) AS quirurgicas
WHERE medicas >= 1 AND quirurgicas >= 1
RETURN h1.nombre AS hospital_1, h2.nombre AS hospital_2, medicas, quirurgicas
ORDER BY hospital_1, hospital_2;
