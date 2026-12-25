// Uniqueness of identifiers (same IDs as in MongoDB). Run once before the load.
CREATE CONSTRAINT centro_id IF NOT EXISTS FOR (c:Centro) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT especialidad_id IF NOT EXISTS FOR (e:Especialidad) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT municipio_ine IF NOT EXISTS FOR (m:Municipio) REQUIRE m.cod_ine IS UNIQUE;
CREATE CONSTRAINT distrito_id IF NOT EXISTS FOR (d:Distrito) REQUIRE d.id IS UNIQUE;
