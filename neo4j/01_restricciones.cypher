// Unicidad de identificadores (mismos IDs que en MongoDB). Ejecutar una vez antes de la carga.
CREATE CONSTRAINT centro_id IF NOT EXISTS FOR (c:Centro) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT especialidad_id IF NOT EXISTS FOR (e:Especialidad) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT municipio_ine IF NOT EXISTS FOR (m:Municipio) REQUIRE m.cod_ine IS UNIQUE;
CREATE CONSTRAINT distrito_id IF NOT EXISTS FOR (d:Distrito) REQUIRE d.id IS UNIQUE;
