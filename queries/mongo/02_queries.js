// Run in the mongosh console of Compass, with your database selected.

// ---------------------------------------------------------------- 1
// Hospitals of a given municipality, sorted by name
db.centros.find(
  { tipo: "HOSPITAL", "ubicacion.municipio": "Madrid" },
  { nombre: 1, "ubicacion.municipio": 1, "ubicacion.direccion": 1 }
).sort({ nombre: 1 });

// ---------------------------------------------------------------- 2
// Specialty centres linked to a given hospital, with their municipality and district
db.centros.find(
  { tipo: "CEP", "hospitales_vinculados.hosp_id": "HOSP_12OCT" },
  { nombre: 1, "ubicacion.municipio": 1, "ubicacion.distrito.nombre": 1 }
).sort({ nombre: 1 });

// ---------------------------------------------------------------- 3
// Hospitals that offer a given specialty, and in which area (medical/surgical)
db.centros.find(
  { tipo: "HOSPITAL", "oferta.esp_id": "ESP_DERMATOLOGIA" },
  { nombre: 1, oferta: { $elemMatch: { esp_id: "ESP_DERMATOLOGIA" } } }
).sort({ nombre: 1 });

// ---------------------------------------------------------------- 4
// Specialties of a given area in a given hospital
db.centros.find(
  { _id: "HOSP_LAPAZ" },
  {
    nombre: 1,
    oferta: {
      $filter: {
        input: "$oferta",
        as: "o",
        cond: { $eq: ["$$o.area", "quirurgica"] }
      }
    }
  }
);

// ---------------------------------------------------------------- 5
// Hospitals with offer in both areas (medical and surgical)
db.centros.find(
  { tipo: "HOSPITAL", "oferta.area": { $all: ["medica", "quirurgica"] } },
  { nombre: 1 }
).sort({ nombre: 1 });

// ---------------------------------------------------------------- 6
// Specialty centres of a given Madrid district, with their hospital
db.centros.find(
  { tipo: "CEP", "ubicacion.municipio": "Madrid", "ubicacion.distrito.nombre": "Usera" },
  { nombre: 1, "ubicacion.distrito.nombre": 1, "hospitales_vinculados.hosp_id": 1 }
);