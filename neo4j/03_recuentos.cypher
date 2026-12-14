// Comprobación tras la carga (repetir la carga no debe cambiar estos números)
MATCH (n) RETURN labels(n) AS etiquetas, count(*) AS nodos ORDER BY nodos DESC;
MATCH ()-[r]->() RETURN type(r) AS relacion, count(*) AS total ORDER BY total DESC;
// Integridad: CEP sin hospital vinculado / centros de Madrid sin distrito
MATCH (c:CentroEspecialidades) WHERE NOT (c)-[:VINCULADO_A]->(:Hospital) RETURN 'CEP sin vinculo' AS problema, c.id;
MATCH (c:Centro)-[:UBICADO_EN]->(:Municipio {cod_ine:'28079'}) WHERE NOT (c)-[:EN_DISTRITO]->() RETURN 'Madrid sin distrito' AS problema, c.id;
