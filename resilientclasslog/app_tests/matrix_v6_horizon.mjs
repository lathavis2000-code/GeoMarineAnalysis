// Verdict-state matrix, PER HORIZON (docs/25b): V-USE (h4 x h8) x V-IMP (h4 x h8) x data situation, every cell fresh.
// Oracle written from the rules (not from the page): real data draws a horizon only if ITS verdict is ADOPT/KEEP-EXPERIMENTAL and the gate passes,
// h = 8 never without h = 4, ADOPT on the baseline product (usage, F6) is clamped to KEEP-EXPERIMENTAL, DROP / unregistered never draws, the demo draws everything.
// Invariants per cell: headline, page tag, card tags, "No forecast" lines, marks, legend, step shape, hit points, aria text, state: no contradictions.
// Run: node app_tests/matrix_v6_horizon.mjs   (writes app_tests/matrix_v6_horizon.json)
import fs from "fs"; import path from "path";
import { launch, open, here, mk } from "./ui_v6_lib.mjs";
const R = mk("matrix_v6_horizon");
const browser = await launch();
const VV = [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"], al = v => v === "ADOPT" || v === "KEEP-EXPERIMENTAL";
const SIT = [["rich-fresh", "rich", null, true, true, false], ["rich-stale", "rich", 30, false, false, false], ["thin", "min", null, false, false, false], ["partial", "partial", null, true, false, false], ["empty", "empty", null, false, false, false], ["demo", "empty", null, true, true, true]];
const { ctx, page, errs, net } = await open(browser, { w: 1280 });
await page.click("[data-a=tab][data-v=fore]");
const cells = []; let bad = 0, n = 0;
for (const [name, fx, shift, gU, gI, demo] of SIT) {
  await page.evaluate(([fx, shift]) => {
    RCLApp.clearDemo(); RCLApp.setMins(null); RCLApp.setToday(null); RCLApp.useFixture(fx);
    if (shift !== null) { const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + shift); RCLApp.setToday(d.toISOString().slice(0, 10)); }
  }, [fx, shift]);
  if (demo) { await page.evaluate(() => RCLApp.setVerdict(null)); await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner.rb"); }
  for (const u4 of VV) for (const u8 of VV) for (const i4 of VV) for (const i8 of VV) {
    const got = await page.evaluate(([u4, u8, i4, i8]) => {
      RCLApp.setVerdict({ use: { h4: u4, h8: u8 }, imp: { h4: i4, h8: i8 } });
      const root = document.querySelector("[data-state]"), A = document.querySelector("[data-chart=use]"), B = document.querySelector("[data-chart=seem]");
      const marks = c => c ? [...new Set([...c.querySelectorAll("[data-mark]")].map(m => m.dataset.mark))].sort().join(",") : "";
      const leg = c => c ? [...c.querySelectorAll("[data-legend]")].map(l => l.dataset.legend).sort().join(",") : "";
      const tag = c => c ? [...c.querySelectorAll(".tag")].map(t => t.textContent.trim()).join("|") : "";
      const fl = A && A.querySelector("[data-mark=forecast]"), hits = A ? [...A.querySelectorAll(".vz-hit")].filter(h => /recent average|Recent average/.test(h.dataset.tip || "")).length : 0;
      const svgA = A && A.querySelector("svg.vz-svg"), svgB = B && B.querySelector("svg.vz-svg");
      return { state: root.dataset.state, a: root.dataset.a, b: root.dataset.b, ha: root.dataset.ha, hb: root.dataset.hb, head: document.querySelector("h1").textContent,
        pageTag: [...document.querySelectorAll(".vhead .tag")].map(t => t.textContent.trim()).join("|"), ribbon: !!document.querySelector(".synbanner.rb"),
        marksA: marks(A), legA: leg(A), tagA: tag(A), marksB: marks(B), legB: leg(B), tagB: tag(B), rowsB: B ? B.querySelectorAll("[data-mark=eh]").length : 0, hasB: !!B && !!B.querySelector("svg.vz-svg"),
        nofcA: !!(A && A.querySelector('[data-msg=history]')), nofcB: !!(B && B.querySelector('[data-msg=history]')), ghost: !!document.querySelector(".ghostcard"),
        steps: fl ? (fl.getAttribute("d").match(/L/g) || []).length : 0, hits, valLabels: A ? A.querySelectorAll("text.val").length : 0,
        ariaA: svgA ? svgA.getAttribute("aria-label") || (svgA.querySelector("title") || {}).textContent || "" : "", ariaB: svgB ? svgB.getAttribute("aria-label") || (svgB.querySelector("title") || {}).textContent || "" : "",
        bodyNoFc: /No forecast/.test(root.innerText) };
    }, [u4, u8, i4, i8]);
    n++;
    // ---- oracle ----
    const U4 = u4 === "ADOPT" ? "KEEP-EXPERIMENTAL" : u4, U8r = u8 === "ADOPT" ? "KEEP-EXPERIMENTAL" : u8, U8 = al(U4) ? U8r : null;   // F6 clamp; h8 never without h4
    const I4 = i4, I8 = al(I4) ? (I4 === "KEEP-EXPERIMENTAL" && i8 === "ADOPT" ? "KEEP-EXPERIMENTAL" : i8) : null;
    const a4 = demo || (al(U4) && gU), a8 = a4 && (demo || al(U8)), b4 = demo || (al(I4) && gI), b8 = b4 && (demo || al(I8));
    const stA = a4 ? "FC" : (!demo && !al(U4)) ? "HIST" : "WAIT", stB = b4 ? "FC" : (!demo && !al(I4)) ? "HIST" : "WAIT";
    const state = stA === "WAIT" ? "F-MIN" : stB === "WAIT" ? "F-PARTIAL" : (stA === "FC" || stB === "FC") ? (demo ? "F-DEMO" : "F-RICH") : "F-HISTORY";
    const head = stA === "FC" && stB === "FC" ? "If recent weeks continue" : stA === "FC" ? "AI use if recent weeks continue" : stB === "FC" ? "Ratings if recent weeks continue" : (stA === "WAIT" || stB === "WAIT") ? "Not enough data yet" : "No forecast available";
    const keepB = (b4 && I4 === "KEEP-EXPERIMENTAL") || (b8 && I8 === "KEEP-EXPERIMENTAL");
    const pageTag = !demo ? "" : (!al(U4) || !al(U8r) || !al(I4) || !al(i8)) ? "Illustration, model not validated" : (U4 === "KEEP-EXPERIMENTAL" || U8r === "KEEP-EXPERIMENTAL" || I4 === "KEEP-EXPERIMENTAL" || I8 === "KEEP-EXPERIMENTAL") ? "Experimental" : "";
    const want = { state, a: state === "F-MIN" ? undefined : stA, head, ha: a4 ? (a8 ? "48" : "4") : "" , hb: b4 ? (b8 ? "48" : "4") : "", pageTag };
    const prob = [];
    const chk = (c, m) => { if (!c) prob.push(m); };
    chk(got.state === want.state, `state ${got.state} want ${want.state}`);
    chk(got.head === head, `headline "${got.head}" want "${head}"`);
    chk(got.pageTag === pageTag, `page tag "${got.pageTag}" want "${pageTag}"`);
    chk(got.ribbon === demo, `ribbon ${got.ribbon}`);
    if (state !== "F-MIN") {
      chk(got.a === stA && got.b === stB, `chart states ${got.a}/${got.b} want ${stA}/${stB}`);
      chk(got.ha === want.ha && got.hb === want.hb, `horizons ${got.ha}/${got.hb} want ${want.ha}/${want.hb}`);
      // chart A: marks, legend, step shape, hit points, value label, no-forecast line, tag, aria
      chk(got.marksA === (a4 ? "forecast,logged,now,range" : "logged,now") || (!got.marksA.includes("logged") && !a4 && got.marksA === ""), `A marks ${got.marksA}`);
      chk(got.legA === (a4 ? "forecast,logged,now,range" : got.marksA.split(",").filter(Boolean).sort().join(",")), `A legend ${got.legA} vs marks ${got.marksA}`);
      chk(got.steps === (a4 ? (a8 ? 3 : 1) : 0), `A forecast line segments ${got.steps} want ${a4 ? (a8 ? 3 : 1) : 0} (4 only = one flat step to week 4, no 8-week step)`);
      chk(got.hits === (a4 ? (a8 ? 2 : 1) : 0) && got.valLabels === (a4 ? 1 : 0), `A forecast hit points ${got.hits}, value labels ${got.valLabels}`);
      chk(got.nofcA === !a4, `A "No forecast" line ${got.nofcA} want ${!a4}`);
      chk(got.tagA === (!demo && a4 ? "Experimental" : ""), `A tag "${got.tagA}"`);
      chk(a4 ? (a8 ? /weeks 5 to 8, likely range/.test(got.ariaA) : /No forecast for weeks 5 to 8/.test(got.ariaA) && !/percent in weeks 5 to 8/.test(got.ariaA)) : /No forecast\. Logged data only/.test(got.ariaA), `A aria "${got.ariaA.slice(0, 160)}"`);
      // chart B
      chk(stB !== "WAIT" ? got.hasB : !got.hasB, `B chart drawn ${got.hasB} in state ${stB}`);
      if (stB !== "WAIT") {
        chk(got.rowsB === (name === "empty" ? 0 : 1) + (b4 ? 1 : 0) + (b8 ? 1 : 0), `B rows ${got.rowsB} want ${(name === "empty" ? 0 : 1) + (b4 ? 1 : 0) + (b8 ? 1 : 0)}`);
        chk(got.nofcB === !b4, `B "No forecast" line ${got.nofcB} want ${!b4}`);
        chk(got.tagB === (!demo && b4 && keepB ? "Experimental" : ""), `B tag "${got.tagB}"`);
        chk(got.legB === "eh,es,ex" || got.rowsB === 0, `B legend ${got.legB}`);
        chk(b4 ? /Next 4 weeks/.test(got.ariaB) && (b8 ? /Next 8 weeks/.test(got.ariaB) : !/Next 8 weeks/.test(got.ariaB)) : !/Next [48] weeks/.test(got.ariaB) && /No forecast\. Logged data only/.test(got.ariaB), `B aria "${got.ariaB.slice(0, 160)}"`);
      }
      chk(got.bodyNoFc === (got.nofcA || got.nofcB || got.head === "No forecast available"), `body "No forecast" text ${got.bodyNoFc} vs lines A ${got.nofcA} B ${got.nofcB}`);
    } else {
      chk(got.ghost && got.marksA === "" && !got.hasB && got.rowsB === 0, "F-MIN draws no forecast marks");
    }
    // real data: DROP / unregistered never draws; no claim words; trend wording never
    if (!demo) { chk(!(!al(U4) && a4) && !(!al(U8) && a8) && !(!al(I4) && b4) && !(!al(I8) && b8), "DROP/unregistered horizon drew a forecast"); }
    chk(!/may rise|may fall|about the same/.test(got.head), "claim headline appeared");
    chk(!/Illustration/.test(got.pageTag) || demo, "illustration tag on real data");
    if (prob.length) { bad++; R.ok(false, `${name} use(${u4},${u8}) imp(${i4},${i8}): ${prob.join("; ")}`); }
    cells.push({ sit: name, u4, u8, i4, i8, state: got.state, head: got.head, ha: got.ha, hb: got.hb, pageTag: got.pageTag, tagA: got.tagA, tagB: got.tagB, ok: !prob.length });
  }
}
R.ok(errs.length === 0 && net.length === 0, `page errors ${errs.join("|")} network ${net.join("|")}`);
R.ok(bad === 0, `${n} cells, ${bad} contradictions`);
R.info(`${n} cells (${SIT.length} data situations x 4 x 4 x 4 x 4), ${bad} contradictions, ${errs.length} page errors`);
// the registered pair as a spot check on the shipped page (no hook): rich fresh real data
fs.writeFileSync(path.join(here, "matrix_v6_horizon.json"), JSON.stringify({ n, contradictions: bad, pageErrors: errs.length, cells }, null, 0));
await ctx.close(); await browser.close();
process.exit(R.done() ? 1 : 0);
