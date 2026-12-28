// Counts after the load. Running it again must not change them.
MATCH (n) RETURN labels(n) AS etiquetas, count(*) AS nodos ORDER BY nodos DESC;
MATCH ()-[r]->() RETURN type(r) AS relacion, count(*) AS total ORDER BY total DESC;
// CEPs without a hospital and Madrid centres without a district: both must be empty
MATCH (c:CentroEspecialidades) WHERE NOT (c)-[:VINCULADO_A]->(:Hospital) RETURN 'CEP sin vinculo' AS problema, c.id;
MATCH (c:Centro)-[:UBICADO_EN]->(:Municipio {cod_ine:'28079'}) WHERE NOT (c)-[:EN_DISTRITO]->() RETURN 'Madrid sin distrito' AS problema, c.id;
// Summary
MATCH (h:Hospital)<-[:VINCULADO_A]-(:CentroEspecialidades) RETURN count(DISTINCT h) AS hospitales_con_centro_vinculado;
MATCH (:Hospital)-[o:OFRECE]->(e:Especialidad) RETURN o.area AS area, count(DISTINCT e) AS especialidades ORDER BY area;
MATCH (h:Hospital)-[:OFRECE]->(e:Especialidad) WITH e, count(DISTINCT h) AS n WHERE n >= 3 RETURN count(e) AS especialidades_en_3_o_mas_hospitales;
MATCH (h:Hospital) WHERE EXISTS { (h)-[:OFRECE {area:'medica'}]->() } AND EXISTS { (h)-[:OFRECE {area:'quirurgica'}]->() } RETURN count(h) AS hospitales_con_ambas_areas;
MATCH (:Centro)-[:UBICADO_EN]->(m:Municipio) RETURN count(DISTINCT m) AS municipios_con_centros;
