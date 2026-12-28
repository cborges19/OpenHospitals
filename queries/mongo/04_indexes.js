// Indexes on centros, comparing the execution plan before and after.

// Prints the main figures of an execution plan
function plan(cursor) {
  const e = cursor.explain("executionStats");
  const stages = [];
  let s = e.queryPlanner.winningPlan;
  while (s) { stages.push(s.stage + (s.indexName ? " (" + s.indexName + ")" : "")); s = s.inputStage; }
  print("  plan:", stages.join(" <- "));
  print("  keys examined:", e.executionStats.totalKeysExamined,
        "| docs examined:", e.executionStats.totalDocsExamined,
        "| returned:", e.executionStats.nReturned,
        "| time (ms):", e.executionStats.executionTimeMillis);
}

// Runs the query 1000 times inside the server to get a measurable time
function time1000(filter, sort) {
  const pipeline = [
    { $limit: 1 },  // start from one document: Atlas does not allow db.aggregate
    { $project: { i: { $range: [0, 1000] } } },
    { $unwind: "$i" },
    { $lookup: {
        from: "centros", let: { i: "$i" }, as: "r",
        pipeline: [
          { $match: Object.assign({}, filter, { $expr: { $gte: ["$$i", 0] } }) },
          { $sort: sort },
          { $project: { nombre: 1 } }
        ] } },
    { $count: "runs" }
  ];
  const totals = [];
  let lookup;
  for (let k = 0; k < 5; k++) {
    lookup = db.centros.aggregate(pipeline).explain("executionStats").stages.find(s => s.$lookup);
    totals.push(Number(lookup.executionTimeMillisEstimate));
  }
  const mean = totals.reduce((a, b) => a + b, 0) / totals.length;
  print("  1000 runs, total (ms), 5 measures:", totals.join(", "),
        "| mean per query (ms):", (mean / 1000).toFixed(3));
  print("  in the 1000 runs: keys examined:", Number(lookup.totalKeysExamined),
        "| docs examined:", Number(lookup.totalDocsExamined),
        "| collection scans:", Number(lookup.collectionScans),
        "| index used:", lookup.indexesUsed.join(", ") || "none");
}

// Start without indexes
try { db.centros.dropIndex("tipo_municipio_nombre"); } catch (e) {}
try { db.centros.dropIndex("oferta_esp_id"); } catch (e) {}

// Index 1, for query 3 of 02_queries.js
var f3 = { tipo: "HOSPITAL", "oferta.esp_id": "ESP_DERMATOLOGIA" };
var q3 = () => db.centros.find(f3, { nombre: 1 }).sort({ nombre: 1 });
print("Index 1 - before:");
plan(q3());
time1000(f3, { nombre: 1 });
db.centros.createIndex({ "oferta.esp_id": 1 }, { name: "oferta_esp_id" });
print("Index 1 - after:");
plan(q3());
time1000(f3, { nombre: 1 });

// Index 2, for query 1 of 02_queries.js
var f1 = { tipo: "HOSPITAL", "ubicacion.municipio": "Madrid" };
var q1 = () => db.centros.find(f1, { nombre: 1 }).sort({ nombre: 1 });
print("\nIndex 2 - before:");
plan(q1());
time1000(f1, { nombre: 1 });
db.centros.createIndex({ tipo: 1, "ubicacion.municipio": 1, nombre: 1 }, { name: "tipo_municipio_nombre" });
print("Index 2 - after:");
plan(q1());
time1000(f1, { nombre: 1 });

// Same comparison with 50,000 test documents

var TEST = "centros_prueba_indices";
var N = 50000;
db.getCollection(TEST).drop();
var specs = db.especialidades.find().sort({ _id: 1 }).toArray().map(e => e._id);
var fake = [];
for (let i = 0; i < N; i++) {
  fake.push({
    _id: "TEST_" + i,
    tipo: i % 10 === 0 ? "HOSPITAL" : "CEP",
    nombre: "Centro de prueba " + i,
    ubicacion: { municipio: i % 49 === 0 ? "Madrid" : "Otro" },
    oferta: [0, 1, 2, 3, 4].map(k => ({ esp_id: specs[(i + k * 4) % specs.length] }))
  });
}
db.getCollection(TEST).insertMany(fake);
// Plus the 16 real centres
db.getCollection(TEST).insertMany(db.centros.find({},
  { tipo: 1, nombre: 1, "ubicacion.municipio": 1, "oferta.esp_id": 1 }).toArray());
var t = db.getCollection(TEST);
var st = t.stats();
print("\nTest collection:", t.countDocuments(), "documents,",
      (st.size / 1024 / 1024).toFixed(1), "MB of data");

// Prints the plan and the server time of 3 runs
function planTest(filter) {
  const times = [];
  let e;
  for (let k = 0; k < 3; k++) {
    e = t.find(filter, { nombre: 1 }).sort({ nombre: 1 }).explain("executionStats");
    times.push(e.executionStats.executionTimeMillis);
  }
  const stages = [];
  let s = e.queryPlanner.winningPlan;
  while (s) { stages.push(s.stage + (s.indexName ? " (" + s.indexName + ")" : "")); s = s.inputStage; }
  print("  plan:", stages.join(" <- "));
  print("  keys examined:", e.executionStats.totalKeysExamined,
        "| docs examined:", e.executionStats.totalDocsExamined,
        "| returned:", e.executionStats.nReturned,
        "| time (ms), 3 runs:", times.join(", "));
}

print("Test index 1 - before:");
planTest(f3);
t.createIndex({ "oferta.esp_id": 1 }, { name: "oferta_esp_id" });
print("Test index 1 - after:");
planTest(f3);

print("Test index 2 - before:");
planTest(f1);
t.createIndex({ tipo: 1, "ubicacion.municipio": 1, nombre: 1 }, { name: "tipo_municipio_nombre" });
print("Test index 2 - after:");
planTest(f1);

t.drop();
print("Test collection dropped. centros:", db.centros.countDocuments(), "documents.");

// Resulting indexes
print("\nIndexes on centros:");
db.centros.getIndexes().forEach(i => print(" ", i.name, JSON.stringify(i.key)));
