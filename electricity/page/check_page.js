// Takes the script out of the finished page and compares its answers with Python. Run:
//     node electricity/page/check_page.js
const fs = require("fs"), path = require("path");
const page = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
const engine = page.match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const estimate = new Function(engine + "; return estimate;")();
const names = { units: "units", low: "low", high: "high", limit: "limit", answer: "answer", bill: "bill", bill_low: "billLow",
                bill_high: "billHigh", pay: "pay", pay_low: "payLow", pay_high: "payHigh", per_day_now: "perDayNow", per_day_safe: "perDaySafe" };
let worst = 0, wrong = 0, nearEdge = 0;
const cases = JSON.parse(fs.readFileSync(path.join(__dirname, "cases.json"), "utf8"));
for (const { family: f, python } of cases) {
  const js = estimate({ city: f.city, start: f.start, days: f.days, used: f.used, last3: f.last_3, lastUnits: f.last_units,
                        monthDays: 30, isProtected: f.protected, kw: f.kw });
  for (const name of ["units", "low", "high"]) worst = Math.max(worst, Math.abs(js[names[name]] / python[name] - 1));
  // The stored numbers are rounded, so a value just beside .5 units or a limit may fall on the other side.
  const beside = ["units", "low", "high"].some(n => Math.abs(python[n] % 1 - 0.5) < 0.01 || Math.abs(python[n] - python.limit) < 0.1);
  const same = Object.keys(names).every(n => typeof python[n] === "number"
    ? Math.abs(js[names[n]] - python[n]) <= 0.001 * Math.abs(python[n]) + 0.01 : js[names[n]] === python[n]);
  if (!same) beside ? nearEdge++ : (wrong++, console.log("different:", f, python, js));
}
console.log(`${cases.length} families. Largest difference in units: ${(worst * 100).toFixed(4)}%. ` +
            `Different answers: ${wrong}. On the edge of a unit or limit: ${nearEdge}.`);
process.exit(wrong || worst > 0.00005 ? 1 : 0);
