# Informe de validación

Generado por `src/construir_carga.py` a partir de `data/*.csv`.

## Mínimos de la rúbrica (Parte A.2)

| Requisito | Mínimo | Tenemos | ¿Cumple? |
|---|---|---|---|
| Hospitales | 6 | 6 | sí |
| Centros de especialidades | 8 | 10 | sí |
| Hospitales con algún centro vinculado | 4 | 5 | sí |
| Especialidades distintas con oferta | 10 | 19 | sí |
| Especialidades del área médica | 4 | 9 | sí |
| Especialidades del área quirúrgica | 4 | 9 | sí |
| Especialidades ofrecidas en 3 o más hospitales | 3 | 17 | sí |
| Hospitales con especialidades de las dos áreas | 6 | 6 | sí |
| Municipios | 3 | 5 | sí |

## Errores

Ninguno.

## Registros generados

- MongoDB: 16 centros, 5 municipios, 19 especialidades
- Neo4j: 10 `VINCULADO_A`, 94 `OFRECE` de hospitales, 103 `OFRECE` de CEP

Las discrepancias entre fuentes y las decisiones tomadas a mano están en `data/sources/PROCEDENCIA.md`.
