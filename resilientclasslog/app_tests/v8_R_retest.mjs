// v8 RETEST after fix round 1 (docs/42 "Retest after fix round 1"). Independent of the fixer's test edits and of v8_T_lib.mjs.
// Teacher's view at 390x844, headless chromium, no network, app is read only. Usage: node v8_R_retest.mjs
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const V8 = path.resolve(here, "../starter/ai_class_log_v8_proposed.html"), V7 = path.resolve(here, "../starter/ai_class_log_v7_proposed.html");
const KEY = "aiclasslog.v8proposed";
let pass = 0, fail = 0; const out = [];
const ok = (id, c, msg, extra) => { c ? pass++ : fail++; const l = (c ? "ok   " : "FAIL ") + id + " - " + msg + (extra !== undefined ? " :: " + (typeof extra === "string" ? extra : JSON.stringify(extra)).slice(0, 500) : ""); out.push(l); console.log(l); };
const info = m => console.log("     " + m);

const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true });
const p = await ctx.newPage(); const errs = [], net = [];
p.on("console", m => { if (m.type() === "error" || m.type() === "warning") errs.push(m.type() + ": " + m.text()); });
p.on("pageerror", e => errs.push("PAGEERR " + e));
p.on("request", r => { if (!/^(file|data|blob):/.test(r.url())) net.push(r.url()); });
await p.clock.install({ time: new Date("2026-12-03T08:00:00") });
await p.goto("file://" + V8);
await p.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length);

let taps = 0;
const idle = () => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });
const tap = async s => { taps++; await p.click(s); await p.waitForTimeout(40); };
const tab = async t => { taps++; await p.click(`[data-a=tab][data-v=${t}]`); await idle(); await p.waitForTimeout(80); };
const appText = () => p.evaluate(() => document.getElementById("app").innerText);
const stored = () => p.evaluate(k => JSON.parse(localStorage.getItem(k) || "null"), KEY);
const olds = () => p.evaluate(() => { const e = document.getElementById("outlook"); return e ? { ...e.dataset } : null; });
const yk = (o, k) => (o["y" + k] || "").split(",").map(Number);
const sel = async (id, label) => { await p.selectOption("#" + id, { label }); await idle(); await p.waitForTimeout(80); };
const toastTxt = () => p.evaluate(() => document.getElementById("toastHost").innerText.replace(/\s+/g, " ").trim());

// what a teacher sees on each tab, to compare before demo / after Clear demo / after Clear all + Undo
async function teacherView() {
  const v = {};
  await tab("log"); v.log = await p.evaluate(() => (document.getElementById("app").innerText.match(/\d+ of \d+ logged/) || [""])[0] + " | classes " + [...document.querySelectorAll("[data-a=class]")].map(x => x.innerText.trim()).join(","));
  await tab("history"); v.history = await p.evaluate(() => [...document.querySelectorAll(".card.entry")].map(e => e.innerText.replace(/\s+/g, " ").trim()).join(" || "));
  await tab("insights"); v.insights = await p.evaluate(() => { const r = document.querySelector("[data-results]"); return (r ? r.dataset.results + ": " + r.innerText.replace(/\s+/g, " ") : "none"); });
  await tab("resil"); v.resil = await p.evaluate(() => { const r = document.querySelector("[data-state]"); return r ? r.dataset.state : null; });
  await tab("fore"); v.fore = await p.evaluate(() => { const e = document.getElementById("outlook"); return e ? e.dataset.outlookState + " | " + [...e.querySelectorAll("[data-pg]")].map(x => x.dataset.pg + ":" + x.innerText.replace(/\s+/g, " ")).join(" | ") : "no outlook"; });
  await tab("setup"); v.setup = await p.evaluate(() => (/Bio P2/.test(document.getElementById("app").innerText + [...document.querySelectorAll("input,select")].map(i => i.value).join(" ")) ? "Bio P2 listed" : "Bio P2 missing"));
  v.src = await p.evaluate(() => { const b = document.querySelector("[data-a=src][aria-pressed=true]"); return b ? b.dataset.v : "none"; });
  return v;
}

try {
  // 1 fresh start
  ok("R1", /Add your classes first/.test(await appText()), "fresh start asks to add classes");
  // 2 Setup: add class
  await tab("setup"); await p.fill("#newName", "Bio P2"); await p.selectOption("#newBand", "9-12"); await p.selectOption("#newSubj", "Science"); await tap("[data-a=addclass]");
  ok("R2", (await stored()).classes.length === 1 && (await stored()).classes[0].name === "Bio P2", "class added in Setup");
  // 3 No-AI quiz, average 71, few taps
  taps = 0; await tab("log");
  await tap("[data-a=task][data-v=quiz]"); await p.fill("#avgIn", "71"); await tap("[data-a=use][data-v=none]");
  let st = await stored(); const e1 = st.entries[0];
  ok("R3", st.entries.length === 1 && e1.use === "none" && e1.task === "quiz" && e1.avg === 71, `No-AI quiz avg 71 saved in ${taps} taps + typing (Log tab, Quiz, No AI)`, e1 && { use: e1.use, task: e1.task, avg: e1.avg });
  ok("R3b", taps <= 4, "No-AI result needs at most 4 taps", taps);
  // 4 students-AI homework avg 78
  taps = 0; await tab("log"); await tap("[data-a=class]");
  if (await p.$("[data-a=sess][data-v=new]")) await tap("[data-a=sess][data-v=new]");
  await tap("[data-a=use][data-v=students]"); await tap("[data-a=int][data-v=little]"); await tap("[data-a=task][data-v=homework]"); await p.fill("#avgIn", "78"); await tap("[data-a=save]");
  st = await stored(); const e2 = st.entries.find(e => e.use === "students");
  ok("R4", st.entries.length === 2 && e2 && e2.task === "homework" && e2.avg === 78 && e2.sid === 2, `students-AI homework avg 78 saved as session 2 (${taps} taps)`, e2 && { task: e2.task, avg: e2.avg, sid: e2.sid, int: e2.int });
  // 5 History shows both with class averages
  await tab("history"); const hist = await p.evaluate(() => [...document.querySelectorAll(".card.entry")].map(e => e.innerText.replace(/\s+/g, " ")));
  const hj = hist.join(" || ");
  ok("R5", /Class average 71%/.test(hj) && /Class average 78%/.test(hj), "History shows both entries with class averages", hj.slice(0, 300));
  // 6 Delete one, Undo restores it in its place
  const before = (await stored()).entries.map(e => e.id).join(",");
  await p.click("[data-a=del]"); await p.waitForTimeout(600); await p.click("[data-a=del].armed"); await p.waitForTimeout(80);
  const nDel = (await stored()).entries.length, tDel = await toastTxt();
  const u = await p.$("#toastHost [data-a=undodel]"); if (u) await u.click(); await p.waitForTimeout(80);
  const after = (await stored()).entries.map(e => e.id).join(",");
  const hist2 = await p.evaluate(() => [...document.querySelectorAll(".card.entry")].map(e => e.innerText.replace(/\s+/g, " ")).join(" || "));
  ok("R6", nDel === 1 && !!u && after === before && /71%/.test(hist2) && /78%/.test(hist2), "History Delete removes one; Undo puts it back (same ids, same order, both shown)", { nDel, tDel });
  // 7 Insights Results logged counts
  await tab("insights"); const ins = await p.evaluate(() => { const r = document.querySelector("[data-results]"); return r ? { n: r.dataset.results, t: r.innerText.replace(/\s+/g, " ") } : null; });
  ok("R7", ins && ins.n === "2" && /Quizzes and tests: 1 result, class average 71%/.test(ins.t) && /Homework: 1 result, class average 78%/.test(ins.t), "Insights Results logged counts both kinds with averages", ins);
  // 8 Forecast outlook gate: 8-averages bar and a reach date
  await tab("fore"); const g = await p.evaluate(() => { const e = document.getElementById("outlook"); if (!e) return null; const q = k => { const x = e.querySelector(`[data-pg=${k}]`); return x ? x.innerText.replace(/\s+/g, " ") + " [" + x.getAttribute("aria-valuemax") + "]" : null; }; return { st: e.dataset.outlookState, avg: q("avg"), span: q("span") }; });
  ok("R8", g && g.st === "OL-WAIT" && /6 more results with a class average/.test(g.avg || "") && /\[8\]/.test(g.avg || ""), "outlook waits; bar asks for 8 results with a class average (6 more)", g);
  ok("R8b", /reached in the week of .*\d{4}/.test(g && g.span || ""), "span bar names the week the span is reached", g && g.span);
  const mine1 = await teacherView(); info("my data view: " + JSON.stringify(mine1).slice(0, 900));

  // 9 Setup: demo defaults
  await tab("setup");
  const df = await p.evaluate(() => ["classrooms", "weeks", "seed"].map(k => document.getElementById("df-" + k).value));
  ok("R9", df[1] === "60", "demo form default weeks is 60", df);
  await p.click("[data-a=demogen]"); await idle(); await p.waitForTimeout(200);
  const dmStats = await p.evaluate(() => { const s = document.getElementById("demoStats"); return s ? { ...s.dataset } : null; });
  ok("R9b", dmStats && dmStats.weeks === "60", "demo generated with 60 weeks", dmStats);
  // 10 outlook charts Year 1..10, Chances lists Year 1..10
  await tab("fore"); let o = await olds();
  const ax = await p.evaluate(() => ["ol-learn", "ol-free"].map(c => { const s = document.querySelector(`#outlook [data-chart=${c}] svg.vz-svg`); return s ? [...s.querySelectorAll("text")].map(t => t.textContent.trim()) : []; }));
  const yrs = ["Now", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"];
  ok("R10", o.outlookState === "OL-READY" && ax.every(a => yrs.every(y => a.includes(y))), "both outlook charts label Now and Years 1..10", { st: o.outlookState, cls: o.olClass, learn: ax[0].join(" "), free: ax[1].join(" ") });
  const odds = await p.evaluate(() => { const s = document.querySelector("#outlook [data-chart=ol-odds]"); return s ? s.innerText.replace(/\s+/g, " ") + " " + [...s.querySelectorAll("svg text")].map(t => t.textContent).join(" ") : ""; });
  ok("R10b", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].every(k => new RegExp("Year " + k + "\\b").test(odds)), "Chances card lists Year 1..10", odds.slice(0, 300));
  // labels fit inside the chart at 390
  const fit = await p.evaluate(() => [...document.querySelectorAll("#outlook svg")].every(s => { const r = s.getBoundingClientRect(); return [...s.querySelectorAll("text")].every(t => { const q = t.getBoundingClientRect(); return q.width === 0 || (q.left >= r.left - 1 && q.right <= r.right + 1); }); }));
  ok("R10c", fit, "all outlook chart labels inside their svg at 390 px");
  const asLogged = await olds(); info(`as logged (${asLogged.olClass}) Y10 L50 ${yk(asLogged, 10)[0]} F50 ${yk(asLogged, 10)[3]} R50 ${yk(asLogged, 10)[10]} pTip ${yk(asLogged, 10)[8]}`);
  // 11 Everyday: most of it lowers Learning without AI vs No AI
  await sel("ol-everyday", "No AI"); const oNone = await olds();
  await sel("ol-everyday", "Students: most of it"); const oHeavy = await olds();
  info(`Everyday No AI F50 Y10 ${yk(oNone, 10)[3]} pTip ${yk(oNone, 10)[8]}; most of it F50 ${yk(oHeavy, 10)[3]} pTip ${yk(oHeavy, 10)[8]}`);
  ok("R11", yk(oHeavy, 10)[3] < yk(oNone, 10)[3] - 1, "Everyday 'Students: most of it' lowers Learning without AI Year 10 vs 'No AI' (by more than 1 point)", [yk(oNone, 10)[3], yk(oHeavy, 10)[3]]);
  // 12 toggles raise Learning without AI and lower tipping (under everyday most of it)
  await tap("[data-a=olt][data-v=redesign]"); await idle(); const oR = await olds();
  await tap("[data-a=olt][data-v=found]"); await idle(); const oRF = await olds();
  const pressed = await p.evaluate(() => [...document.querySelectorAll("[data-a=olt]")].map(x => x.dataset.v + "=" + x.getAttribute("aria-pressed")));
  info(`toggles: F50 ${yk(oHeavy, 10)[3]} -> redesign ${yk(oR, 10)[3]} -> +found ${yk(oRF, 10)[3]}; pTip ${yk(oHeavy, 10)[8]} -> ${yk(oR, 10)[8]} -> ${yk(oRF, 10)[8]}`);
  ok("R12", yk(oR, 10)[3] > yk(oHeavy, 10)[3] && yk(oRF, 10)[3] >= yk(oR, 10)[3] && yk(oRF, 10)[3] > yk(oHeavy, 10)[3], "Redesigned then AI-free foundations raise Learning without AI", pressed);
  ok("R12b", yk(oR, 10)[8] <= yk(oHeavy, 10)[8] && yk(oRF, 10)[8] < yk(oHeavy, 10)[8], "and tipping chance goes down");
  // 13 How this forecast works stays open across a select change
  await p.click("#outlook details[data-did=ol-how] summary"); await p.waitForTimeout(60);
  const how0 = await p.evaluate(() => document.querySelector("#outlook details[data-did=ol-how]").open);
  await sel("ol-quiz", "Students: about half");
  const how1 = await p.evaluate(() => { const d = document.querySelector("#outlook details[data-did=ol-how]"); return d && d.open && d.innerText.length > 300; });
  ok("R13", how0 && how1, "How this forecast works stays open (with its text) after a select change", { how0, how1 });
  await p.click("[data-a=olreset]"); await idle(); await p.waitForTimeout(60);
  const oReset = await olds(); ok("R13b", oReset.y10 === asLogged.y10, "Reset returns to the As logged outlook exactly");
  // 14 Clear demo returns to My data, teacher's 2 entries intact on every tab
  await tab("setup"); await p.click("[data-a=democlear]"); await idle(); await p.waitForTimeout(150);
  const mine2 = await teacherView();
  ok("R14", mine2.src === "mine" && (await stored()).entries.length === 2, "Clear demo returns to My data with 2 stored entries", mine2.src);
  const diffs = Object.keys(mine1).filter(k => mine1[k] !== mine2[k]);
  ok("R14b", diffs.length === 0, "every tab shows the same as before the demo", diffs.map(k => k + ": " + mine1[k] + " -> " + mine2[k]).join(" ## "));
  // 15 Clear all + Undo
  const snapStore = JSON.stringify((await stored()).entries);
  await tab("setup"); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(700); /* tooSoon double-tap guard */ await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(150);
  const wiped = await stored(); const wipedText = await appText();
  const uw = await p.$("#toastHost [data-a=undowipe]"); const tW = await toastTxt();
  ok("R15", (!wiped || !wiped.entries || wiped.entries.length === 0) && !!uw, "Clear all removes the data and offers Undo", tW);
  if (uw) await uw.click(); await p.waitForTimeout(150);
  const mine3 = await teacherView();
  const d3 = Object.keys(mine1).filter(k => mine1[k] !== mine3[k]);
  ok("R15b", JSON.stringify((await stored()).entries) === snapStore && d3.length === 0, "Undo restores the stored entries and every tab", d3.map(k => k + ": " + mine1[k] + " -> " + mine3[k]).join(" ## "));
  // persists across reload
  await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length);
  ok("R15c", (await stored()).entries.length === 2 && /Bio P2/.test(await appText()), "restored data survives a reload");
  await p.screenshot({ path: path.join(here, "shots_v8_T", "R_final_390.png"), fullPage: true });
} catch (e) { ok("RX", false, "retest crashed", String(e.stack || e)); }
ok("R-ERR", errs.length === 0, "0 console errors or warnings", errs);
ok("R-NET", net.length === 0, "no network requests", net);

// 16 colour literals v7 vs v8 (whole file, multiset)
const col = src => { const m = src.match(/#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)/g) || []; const c = {}; m.forEach(x => { const k = x.toLowerCase().replace(/\s+/g, ""); c[k] = (c[k] || 0) + 1; }); return c; };
const c7 = col(fs.readFileSync(V7, "utf8")), c8 = col(fs.readFileSync(V8, "utf8"));
const ks = [...new Set([...Object.keys(c7), ...Object.keys(c8)])], cd = ks.filter(k => c7[k] !== c8[k]).map(k => k + " v7 " + (c7[k] || 0) + " v8 " + (c8[k] || 0));
ok("R-COL", cd.length === 0, `colour literal multiset identical v7 vs v8 (${Object.values(c8).reduce((a, b) => a + b, 0)} literals, ${Object.keys(c8).length} distinct)`, cd);
console.log(`\nv8 retest: ${pass} passed, ${fail} failed`);
await b.close();
