// Generates the v2 app's EXTENDED log CSV and context CSV exactly as the app exports them (real UI export
// buttons, headless chromium). Output: app_tests/fixtures/extended_log.csv, extended_context.csv
// Run: node app_tests/export_extended.mjs   (used by tests/test_ingest_extended.py::test_roundtrip_app_export)
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v2_proposed.html");
const E = (o) => ({ id: "e" + Math.random().toString(36).slice(2, 8), sid: 1, flag: "none", note: "", ts: 1, task: null, arr: [], amode: null, resolved: "", tp: "", t: [], s: [], mins: null, comp: null, ...o });
const classes = [
  { id: "c1", name: "=Period 1 Math", band: "6-8", subject: "Math", ctx: { size: 28, iep: "some", policy: "ban", testing: 4, prep: 3, device: 5 } },
  { id: "c2", name: "Period 2, \"English\"", band: "9-12", subject: "ELA", ctx: { size: 24, iep: "many", policy: "unsure", testing: 2, prep: 2, device: 3 } },
  { id: "c3", name: "+Bio", band: "9-12", subject: "Science", ctx: { size: 30, iep: "none", policy: "mandate", testing: 5, prep: 4, device: 4 } }];
const C = (i, o) => ({ classId: classes[i].id, cname: classes[i].name, band: classes[i].band, subject: classes[i].subject, ...o });
const entries = [
  E(C(0, { date: "2025-09-02", use: "both", t: ["plan", "materials"], s: ["explain"], mins: 30, comp: "helped", flag: "concern", task: "practice", tp: "yes", note: "worked =oddly" })),
  E(C(0, { date: "2025-09-02", sid: 2, use: "students", s: ["steps"], comp: "same", flag: "good", resolved: "yes", task: "assessment", amode: "redesigned", arr: ["redesigned_assessment", "tried_new_workflow"] })),
  E(C(0, { date: "2025-09-03", use: "none", arr: ["ai_free_by_design"] })),
  E(C(1, { date: "2025-09-02", use: "teacher", t: ["differentiate"], mins: 15, task: "differentiation", tp: "no" })),
  E(C(1, { date: "2025-09-04", use: "students", s: ["copied", "draft"], comp: "hindered", flag: "concern", task: "foundational_work" })),
  E(C(2, { date: "2025-09-05", use: "none" }))];
const data = { v: 2, classes, entries, hintSeen: true };
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
await page.addInitScript(`localStorage.setItem("aiclasslog.v2proposed", ${JSON.stringify(JSON.stringify(data))})`);
await page.goto(APP);
await page.click('#tabs button:has-text("Setup")');
await page.click('[data-a="exportcsv"]'); const ext = await page.inputValue("#exportBox");
await page.click('[data-a="exportctx"]'); const ctx = await page.inputValue("#exportBox");
await browser.close();
fs.mkdirSync(path.join(here, "fixtures"), { recursive: true });
fs.writeFileSync(path.join(here, "fixtures/extended_log.csv"), ext + "\n");
fs.writeFileSync(path.join(here, "fixtures/extended_context.csv"), ctx + "\n");
console.log(ext.split("\n").length - 1, "log rows;", ctx.split("\n").length - 1, "context rows");
