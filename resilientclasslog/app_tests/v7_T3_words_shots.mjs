// v7 TESTER 3: strict word counts with an independent counter, "things that no longer exist" sweep, screenshots of every tab/source.
import { chromium, open, tab, chk, note, done, SHOTS, gen } from "./v7_T3_lib.mjs";
import path from "path"; import fs from "fs";
const b = await chromium.launch();
// independent counter: visible text nodes via checkVisibility; skip aria-hidden, .sr, hidden, closed details, tab bar, toast, option, tooltip; tokens with a letter; skip the printed "Now" axis tick.
const COUNT = () => { const root = document.querySelector("[data-state]"); if (!root) return null; const words = [];
  const skip = e => !!e.closest('nav, [aria-hidden="true"], .sr, [hidden], .toast, #toastHost, #vzTip, script, style, title, desc, option') || (e.closest("details") && !e.closest("details").open && !e.closest("summary"));
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const out = [];
  while (w.nextNode()) { const n = w.currentNode, e = n.parentElement; if (!e || skip(e)) continue; if (typeof e.checkVisibility === "function" && !e.checkVisibility({ visibilityProperty: true })) continue; const t = n.textContent.trim(); if (!t) continue;
    if (e.closest(".ax") && /^Now$/.test(t)) continue; t.split(/\s+/).forEach(x => { if (/[A-Za-z]/.test(x)) words.push(x); }); out.push(t); }
  root.querySelectorAll("select").forEach(s => { const o = s.selectedOptions[0]; if (o) o.textContent.trim().split(/\s+/).forEach(x => { if (/[A-Za-z]/.test(x)) words.push(x); }); });
  return { n: words.length, text: words.join(" ") }; };
const exp = { "R-RICH": 50, "R-EMPTY": 19, "F-RICH": 45, "F-RICH-trend": 44, "F-PARTIAL": 30, "F-MIN": 30, "R-DEMO": 48, "F-DEMO": 52, "F-DEMO-trend": 49, "R-EMPTY-demo": 41, "F-MIN-demo": 47 }   // fix round 2 (verify 35 D7): legend "6-week average" / "12-week trend", subtitle "% of lessons, weekly", one line "Held flat." (+ "ignores the rise/fall." when the data slope); F-DEMO rising is 52, 2 over like R-DEMO 52 in doc 31 R1, accepted and logged in doc 36;   // fix log 34 (T1-D4): the 1-classroom 12-week demo (seed 1) is made differently now (stronger drift, stratified weekly share), so its screens differ: before 37 and 41, after 41 and 48; both are still inside 50;
const counts = {};
for (const w of [390, 1280]) {
  const { ctx, page: p } = await open(b, { w, dark: w === 390 });
  const cnt = async (name) => { const r = await p.evaluate(COUNT); counts[name + "@" + w] = r.n; if (w === 1280) counts[name + "@text"] = r.text; };
  await tab(p, "resil"); await cnt("R-EMPTY");
  await p.evaluate(() => { RCLApp.loadMine("rich"); RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); }); await tab(p, "resil"); await cnt("R-RICH"); await tab(p, "fore"); await cnt("F-RICH"); await p.click("[data-a=trend]"); await cnt("F-RICH-trend"); await p.click("[data-a=trend]");
  await p.evaluate(() => RCLApp.useFixture("partial")); await tab(p, "fore"); await cnt("F-PARTIAL"); await p.evaluate(() => RCLApp.useFixture("min")); await tab(p, "fore"); await cnt("F-MIN");
  await p.evaluate(() => { RCLApp.useFixture(null); RCLApp.demo.generate({ classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); }); await tab(p, "resil"); await cnt("R-DEMO"); await tab(p, "fore"); await cnt("F-DEMO"); await p.click("[data-a=trend]"); await cnt("F-DEMO-trend");
  await p.evaluate(() => RCLApp.demo.generate({ classrooms: 1, weeks: 12, seed: 1, world: "rising" })); await tab(p, "resil"); await cnt("R-EMPTY-demo"); await tab(p, "fore"); await cnt("F-MIN-demo");
  await ctx.close();
}
for (const k of Object.keys(exp)) { const a = counts[k + "@390"], c = counts[k + "@1280"]; note(`${k}: 390 -> ${a}, 1280 -> ${c} (coder reported ${exp[k]})`); chk(`W ${k} same at both widths`, a === c, `${a} vs ${c}`); chk(`W ${k} equals coder's count ${exp[k]}`, a === exp[k], `independent ${a} vs ${exp[k]}`); if (!/EMPTY|MIN|PARTIAL/.test(k)) chk(`W ${k} within 35..${k === "F-DEMO" ? 52 : 50}`, a >= 35 && a <= (k === "F-DEMO" ? 52 : 50), `${a}`); }
fs.writeFileSync(path.join(SHOTS, "v7_T3_wordlists.json"), JSON.stringify(counts, null, 1));

/* ===== things that no longer exist ===== */
const DEAD = [/Clear demo(?! data)/, /Try demo data/, /Testing sandbox/i, /Synthetic test results/i, /Clear synthetic data/i, /\b100 classrooms?\b/i, /By grade/, /sandbox/i, /Generate again/i, /Add more demo/i, /\bv6\b/i, /2806/, /Computed in \d+ ms/, /Not saved anywhere/i, /simplified Resilience view/i];
for (const dark of [false]) { const { ctx, page: p } = await open(b, { w: 1280 });
  const sweep = async (id) => { for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) { await tab(p, t); await p.evaluate(() => document.querySelectorAll("details").forEach(d => d.open = true)); await p.waitForTimeout(40);
      const txt = await p.evaluate(() => document.body.innerText + " || " + [...document.querySelectorAll("[aria-label],[data-tip],caption,.sr")].map(e => e.getAttribute("aria-label") || e.getAttribute("data-tip") || e.textContent).join(" || "));
      for (const re of DEAD) { const m = txt.match(re); chk(`DEAD ${id} ${t}: ${re}`, !m, "found '" + (m && m[0]) + "'"); } } };
  await sweep("empty mine"); await p.evaluate(() => { RCLApp.loadMine("rich"); RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); }); await sweep("rich mine"); await gen(p, { classrooms: 200, weeks: 40, seed: 400 }); await sweep("demo 200"); await gen(p, { classrooms: 1, weeks: 12, seed: 1 }); await sweep("demo tiny");
  // the old statement '100 Classrooms' must follow the real N
  await tab(p, "setup"); await p.evaluate(() => { const d = document.querySelector("details[data-did=demo-res]"); d.open = true; d.dispatchEvent(new Event("toggle", { bubbles: true })); }); await p.waitForTimeout(200);
  const rt = await p.evaluate(() => document.getElementById("demoCard").innerText); note("researcher panel head (tiny demo): " + rt.replace(/\s+/g, " ").slice(0, 400)); chk("DEAD researcher panel says 1 classroom", /\b1 Classroom/i.test(rt) || !/100/.test(rt), rt.slice(0, 200));
  await ctx.close(); }
// source file scan of user-visible literals
const src = fs.readFileSync(path.resolve(path.dirname(new URL(import.meta.url).pathname), "../starter/ai_class_log_v7_proposed.html"), "utf8");
for (const [re, why] of [[/Try demo data/, "button text"], [/Clear synthetic data/, "old button"], [/Testing sandbox/, "old heading"], [/data-a="demo"\b/, "old v6 demo button hook"], [/data-a="sbgen|data-a="sbclear|data-a="democlearv6/, "old handlers"]]) { const m = src.match(re); chk(`DEAD source ${re}`, !m, "still in source: " + why); }
const unused = ["viewResil", "resCardsHtml", "sbGenerate", "genDemo(", "SB_N", "DEMO_SEED"].filter(k => src.includes(k)); note("legacy identifiers still present in the v7 file: " + unused.join(", "));
await b.close(); process.exit(done("v7_T3_words_shots") ? 1 : 0);
