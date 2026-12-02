// fixer: verdict-state matrix AFTER the 23-01 fix. 6 situations x 4 usage verdicts x 4 ratings verdicts = 96 cells (+16 "clock" cells reported separately).
// Invariants (docs/24 section 2): headline, tags, per-card lines and legends must follow what is DRAWN (DOM marks), never the verdict alone.
import fs from "fs"; import { chromium, open, SNAP, reach } from "./lib.mjs";
const V = [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"], short = v => v === null ? "unset" : v.split("-")[0];
const SIT = { fresh: { fixture: "rich" }, stale: { fixture: "rich", today: "+25" }, thin: { fixture: "min" }, partial: { fixture: "partial" }, empty: { fixture: "empty" }, demo: { fixture: "empty", demo: true } };
const CLOCK = { fixture: "rich", today: "-30" };
const shift = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10);
const b = await chromium.launch(); const { page, errs } = await open(b); const rows = [];
const DOM = () => {
  const root = document.querySelector("[data-state]"), card = id => root.querySelector(`[data-chart="${id}"]`);
  const A = card("use") || card("ghost-a"), B = card("seem") || card("ghost-b");
  const tags = c => c ? [...c.querySelectorAll(".tag")].map(t => t.textContent.trim()) : [];
  const legend = c => c ? [...c.querySelectorAll("[data-legend]")].map(e => e.dataset.legend) : [];
  const txt = c => c ? c.innerText.replace(/\s+/g, " ") : "";
  return { head: root.querySelector("h1").textContent.trim(), a: root.dataset.a || "", b: root.dataset.b || "",
    drawnA: !!(A && A.querySelector('[data-mark=forecast]')), rangeA: !!(A && A.querySelector('[data-mark=range]')),
    drawnB: !!(B && /Next 4 weeks/.test(B.querySelector("svg.vz-svg[role=img]") ? B.querySelector("svg.vz-svg[role=img]").textContent : "")),
    tagsA: tags(A), tagsB: tags(B), tagsPage: tags(root.querySelector(".vhead")), legA: legend(A), legB: legend(B), noFcA: /No forecast\./.test(txt(A)), noFcB: /No forecast\./.test(txt(B)), isGhost: !!root.querySelector("[data-chart=ghost-a]") };
};
async function cell(sn, s, u, i) {
  await reach(page, { tab: "fore", verdict: { use: u, imp: i }, ...s, today: undefined });
  if (s.today) { const d = await page.evaluate(() => { let m = ""; RCLApp.srcData().entries.forEach(e => { if (e.date > m) m = e.date; }); return m; }); await page.evaluate(t => RCLApp.setToday(t), shift(d, +s.today)); await page.waitForTimeout(80); }
  const r = await page.evaluate(SNAP), d = await page.evaluate(DOM);
  return { sit: sn, use: short(u), imp: short(i), state: r.state, ...d, words: r.strict };
}
for (const [sn, s] of Object.entries(SIT)) for (const u of V) for (const i of V) rows.push(await cell(sn, s, u, i));
const clock = []; for (const u of V) for (const i of V) clock.push(await cell("clock", CLOCK, u, i));
await b.close();
fs.writeFileSync(new URL("matrix_fixed.json", import.meta.url), JSON.stringify({ rows, clock }, null, 1));
function bad(r) {
  const e = [], real = r.sit !== "demo", any = r.drawnA || r.drawnB;
  const hf = /continue/.test(r.head), hno = /^(No forecast|Not enough)/.test(r.head);
  if (hf !== any) e.push("headline/forecast mismatch");
  if (any && hno) e.push("no-forecast headline with forecast drawn");
  if (r.drawnA && r.drawnB && r.head !== "If recent weeks continue") e.push("both drawn, wrong headline");
  if (r.drawnA && !r.drawnB && !/^AI use/.test(r.head)) e.push("A only, wrong headline");
  if (!r.drawnA && r.drawnB && !/^Ratings/.test(r.head)) e.push("B only, wrong headline");
  if (r.tagsA.includes("Experimental") && !r.drawnA) e.push("tag on A without forecast");
  if (r.tagsB.includes("Experimental") && !r.drawnB) e.push("tag on B without forecast");
  if (real && r.drawnA && !r.tagsA.includes("Experimental")) e.push("A forecast without ribbon");
  if (real && r.drawnB && (r.imp === "KEEP") !== r.tagsB.includes("Experimental")) e.push("B ribbon != KEEP");
  if (real && r.drawnA && !/KEEP|ADOPT/.test(r.use)) e.push("A forecast with verdict " + r.use);
  if (real && r.drawnB && !/KEEP|ADOPT/.test(r.imp)) e.push("B forecast with verdict " + r.imp);
  if (!real && r.tagsA.length + r.tagsB.length) e.push("card tag on demo");
  if (r.drawnA && r.noFcA) e.push("A says no forecast while drawn"); if (r.drawnB && r.noFcB) e.push("B says no forecast while drawn");
  if (!r.isGhost && !r.drawnA && real && r.a === "HIST" && !r.noFcA) e.push("A history without line"); if (!r.isGhost && !r.drawnB && r.b === "HIST" && !r.noFcB) e.push("B history without line");
  if (r.legA.includes("forecast") !== r.drawnA || r.legA.includes("range") !== r.rangeA) e.push("legend A != marks");
  if (r.legB.length && !r.legB.every(k => /^e[hsx]$/.test(k))) e.push("legend B odd");
  if (r.words > 50 && !(r.sit === "demo")) e.push("words " + r.words);
  return e;
}
let n = 0; for (const r of [...rows, ...clock]) { const e = bad(r); if (e.length) { n++; console.log(JSON.stringify({ sit: r.sit, use: r.use, imp: r.imp, state: r.state, head: r.head, errs: e })); } }
console.log("cells", rows.length, "+ clock", clock.length, "page errors", errs.length, "contradictions", n);
const hist = {}; for (const r of rows) hist[r.sit + "/" + r.state] = (hist[r.sit + "/" + r.state] || 0) + 1; console.log(JSON.stringify(hist));
