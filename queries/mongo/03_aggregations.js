// Aggregation pipelines on the loaded collections.

// 1. Number of hospitals and specialty centres per municipality
db.centros.aggregate([
  { $group: {
      _id: "$ubicacion.municipio",
      hospitales: { $sum: { $cond: [{ $eq: ["$tipo", "HOSPITAL"] }, 1, 0] } },
      centros_especialidades: { $sum: { $cond: [{ $eq: ["$tipo", "CEP"] }, 1, 0] } }
  } },
  { $sort: { _id: 1 } }
]);

// 2. Number of distinct specialty centres linked to each hospital, including hospitals with none
db.centros.aggregate([
  { $match: { tipo: "HOSPITAL" } },
  { $lookup: { from: "centros", localField: "_id", foreignField: "hospitales_vinculados.hosp_id", as: "vinculados" } },
  { $project: { _id: 0, hospital: "$nombre", centros_vinculados: { $size: { $setUnion: ["$vinculados._id", []] } } } },
  { $sort: { centros_vinculados: -1, hospital: 1 } }
]);

// 3. Number of distinct medical and surgical specialties in each hospital
db.centros.aggregate([
  { $match: { tipo: "HOSPITAL" } },
  { $unwind: "$oferta" },
  { $group: {
      _id: "$nombre",
      medicas: { $addToSet: { $cond: [{ $eq: ["$oferta.area", "medica"] }, "$oferta.esp_id", "$$REMOVE"] } },
      quirurgicas: { $addToSet: { $cond: [{ $eq: ["$oferta.area", "quirurgica"] }, "$oferta.esp_id", "$$REMOVE"] } }
  } },
  { $project: { _id: 0, hospital: "$_id", medicas: { $size: "$medicas" }, quirurgicas: { $size: "$quirurgicas" } } },
  { $sort: { hospital: 1 } }
]);

// 4. Specialties present in the most hospitals
db.centros.aggregate([
  { $match: { tipo: "HOSPITAL" } },
  { $unwind: "$oferta" },
  { $group: { _id: "$oferta.especialidad", hospitales: { $addToSet: "$_id" } } },
  { $project: { _id: 0, especialidad: "$_id", num_hospitales: { $size: "$hospitales" } } },
  { $sort: { num_hospitales: -1, especialidad: 1 } }
]);

// 5. Distinct specialties and specialty-centre associations: one specialty in 10 centres is 10 associations
db.centros.aggregate([
  { $unwind: "$oferta" },
  { $group: { _id: null, asociaciones: { $sum: 1 }, especialidades: { $addToSet: "$oferta.esp_id" } } },
  { $project: { _id: 0, asociaciones_especialidad_centro: "$asociaciones", especialidades_distintas: { $size: "$especialidades" } } }
]);
