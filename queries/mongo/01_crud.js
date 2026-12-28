// CRUD on working copies, so the loaded collections are never modified.

// Working copies
db.centros.aggregate([{ $out: "centros_copia" }]);
db.especialidades.aggregate([{ $out: "especialidades_copia" }]);
print("centros_copia:", db.centros_copia.countDocuments(),
      "| especialidades_copia:", db.especialidades_copia.countDocuments());

// Insert 1: new specialty

print("\n== Insert 1: new specialty");
print("Before:", db.especialidades_copia.countDocuments({ _id: "ESP_TEST_GERIATRIA" }));
db.especialidades_copia.insertOne({
  _id: "ESP_TEST_GERIATRIA",
  nombre: "Geriatría (prueba)",
  sinonimos: ["Geriatría"],
  area_referencia: "medica"
});
print("After:", db.especialidades_copia.findOne({ _id: "ESP_TEST_GERIATRIA" }));

// Insert 2: new specialty centre

print("\n== Insert 2: new specialty centre");
print("Before, centres linked to HOSP_GETAFE:",
      db.centros_copia.countDocuments({ "hospitales_vinculados.hosp_id": "HOSP_GETAFE" }));
db.centros_copia.insertOne({
  _id: "CEP_TEST_GETAFE",
  tipo: "CEP",
  nombre: "Centro de Especialidades de prueba Getafe",
  regcess_id: null,
  ubicacion: { cod_ine: "28065", municipio: "Getafe", direccion: "Dirección de prueba", cp: "28901" },
  hospitales_vinculados: [{ hosp_id: "HOSP_GETAFE", tipo: "centro_dependiente" }],
  oferta: [
    { esp_id: "ESP_TEST_GERIATRIA", especialidad: "Geriatría (prueba)" },
    { esp_id: "ESP_NEUMOLOGIA", especialidad: "Neumología" }
  ],
  fuentes: [],
  estado_verificacion: "prueba"
});
print("After, centres linked to HOSP_GETAFE:",
      db.centros_copia.countDocuments({ "hospitales_vinculados.hosp_id": "HOSP_GETAFE" }));
print(db.centros_copia.findOne({ _id: "CEP_TEST_GETAFE" }, { nombre: 1, hospitales_vinculados: 1, oferta: 1 }));

// Update 1: rename a specialty

print("\n== Update 1: rename a specialty in the catalogue and in the offers");
printjson(db.especialidades_copia.findOne({ _id: "ESP_TEST_GERIATRIA" }, { nombre: 1 }));
printjson(db.centros_copia.find({ "oferta.esp_id": "ESP_TEST_GERIATRIA" },
                                  { "oferta.$": 1 }).toArray());
db.especialidades_copia.updateOne(
  { _id: "ESP_TEST_GERIATRIA" },
  { $set: { nombre: "Geriatría y Gerontología (prueba)" }, $addToSet: { sinonimos: "Geriatría y Gerontología" } }
);
db.centros_copia.updateMany(
  { "oferta.esp_id": "ESP_TEST_GERIATRIA" },
  { $set: { "oferta.$[o].especialidad": "Geriatría y Gerontología (prueba)" } },
  { arrayFilters: [{ "o.esp_id": "ESP_TEST_GERIATRIA" }] }
);
printjson(db.especialidades_copia.findOne({ _id: "ESP_TEST_GERIATRIA" }, { nombre: 1, sinonimos: 1 }));
printjson(db.centros_copia.find({ "oferta.esp_id": "ESP_TEST_GERIATRIA" },
                                  { "oferta.$": 1 }).toArray());

// Update 2: add a specialty to a centre

print("\n== Update 2: the new centre adds Cardiología to its offer");
print("Before:", db.centros_copia.findOne({ _id: "CEP_TEST_GETAFE" }).oferta.map(o => o.esp_id).join(", "));
db.centros_copia.updateOne(
  { _id: "CEP_TEST_GETAFE" },
  { $addToSet: { oferta: { esp_id: "ESP_CARDIOLOGIA", especialidad: "Cardiología" } } }
);
print("After: ", db.centros_copia.findOne({ _id: "CEP_TEST_GETAFE" }).oferta.map(o => o.esp_id).join(", "));

// Delete 1: withdraw a specialty

print("\n== Delete 1: withdraw a specialty from the catalogue and from the offers");
print("Before: in catalogue", db.especialidades_copia.countDocuments({ _id: "ESP_TEST_GERIATRIA" }),
      "| centres offering it", db.centros_copia.countDocuments({ "oferta.esp_id": "ESP_TEST_GERIATRIA" }));
db.especialidades_copia.deleteOne({ _id: "ESP_TEST_GERIATRIA" });
db.centros_copia.updateMany({}, { $pull: { oferta: { esp_id: "ESP_TEST_GERIATRIA" } } });
print("After:  in catalogue", db.especialidades_copia.countDocuments({ _id: "ESP_TEST_GERIATRIA" }),
      "| centres offering it", db.centros_copia.countDocuments({ "oferta.esp_id": "ESP_TEST_GERIATRIA" }));

// Delete 2: close a specialty centre

print("\n== Delete 2: close the new centre");
print("Before, centres linked to HOSP_GETAFE:",
      db.centros_copia.countDocuments({ "hospitales_vinculados.hosp_id": "HOSP_GETAFE" }));
db.centros_copia.deleteOne({ _id: "CEP_TEST_GETAFE" });
print("After, centres linked to HOSP_GETAFE: ",
      db.centros_copia.countDocuments({ "hospitales_vinculados.hosp_id": "HOSP_GETAFE" }));

// Every offer and link must point to an existing specialty and hospital
print("\n== Check references");
var badOffer = db.centros_copia.aggregate([
  { $unwind: "$oferta" },
  { $lookup: { from: "especialidades_copia", localField: "oferta.esp_id", foreignField: "_id", as: "esp" } },
  { $match: { esp: { $size: 0 } } },
  { $project: { _id: 1, esp_id: "$oferta.esp_id" } }
]).toArray();
var badLink = db.centros_copia.aggregate([
  { $unwind: "$hospitales_vinculados" },
  { $lookup: { from: "centros_copia", localField: "hospitales_vinculados.hosp_id", foreignField: "_id", as: "hosp" } },
  { $match: { $or: [{ hosp: { $size: 0 } }, { "hosp.tipo": { $ne: "HOSPITAL" } }] } },
  { $project: { _id: 1, hosp_id: "$hospitales_vinculados.hosp_id" } }
]).toArray();
print("Offers with an unknown specialty:", badOffer.length);
print("Links to a missing hospital:     ", badLink.length);
print("Test documents left:",
      db.centros_copia.countDocuments({ _id: /TEST/ }) + db.especialidades_copia.countDocuments({ _id: /TEST/ }));

// Cleanup
db.centros_copia.drop();
db.especialidades_copia.drop();
print("\nWorking copies dropped. Original collections:",
      db.centros.countDocuments(), "centros,", db.especialidades.countDocuments(), "especialidades.");
