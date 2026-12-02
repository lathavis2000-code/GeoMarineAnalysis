// 23-02: prototype the text cut list on a COPY of the shipped page (starter/ is not modified) and count under the STRICT rule.
// usage: node proto_cutlist.mjs  -> writes the copy to $TMPDIR-like scratch path, runs words on it
import fs from "fs"; import path from "path"; import { execFileSync } from "child_process"; import { here } from "./lib.mjs";
const src = fs.readFileSync(path.resolve(here, "../starter/ai_class_log_v6_proposed.html"), "utf8");
const out = process.env.PROTO_OUT || "/tmp/claude-0/-home-user-GeoMarineAnalysis/5be1362a-3052-58c8-ab69-ae3adc068b39/scratchpad/proto_cut.html";
const steps = [
  ["a Teacher only -> Teacher", s => s.split('"Teacher only"').join('"Teacher"')],
  ["a About half -> Half (levels, rows)", s => s.split('"About half"').join('"Half"')],
  ["b Most of the lesson -> Most", s => s.split('"Most of the lesson"').join('"Most"')],
  ["c Subject and grade -> By grade", s => s.split('"Subject and grade"').join('"By grade"').split('>Subject and grade<').join('>By grade<')],
  ["d Need N more lessons -> Need N", s => s.replace(/"Need " \+ (r\.need|ln\.need|o\.need) \+ " more lessons", "mu"\)/g, '"Need " + $1, "mu")')],
  ["e By subject -> Subjects", s => s.split('"By subject"').join('"Subjects"')],
  ["f drop My data / Demo chips (demo chrome)", s => s.replace(/chipBtn\("src", "real", "My data", V6\.src === "real"\) \+ chipBtn\("src", "demo", "Demo", V6\.src === "demo"\)/, '""')],
];
let cur = src, log = [];
for (const [n, f] of steps) { const nx = f(cur); log.push(n + ": " + (nx === cur ? "NO CHANGE" : "applied")); cur = nx; }
fs.writeFileSync(out, cur); console.log(log.join("\n"));
console.log(execFileSync("node", [path.resolve(here, "words.mjs")], { env: { ...process.env, DBG_APP: out } }).toString().split("\n").slice(0, 2).join("\n"));
