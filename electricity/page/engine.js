// The same calculation as electricity/tool/estimate.py and bill.py, but in the browser.
// MODEL holds the numbers that build_page.py took from Python. Nothing is sent anywhere.

const heat = temps => 5 + temps.reduce((sum, t) => sum + Math.max(t - 24, 0), 0) / temps.length;
const cold = temps => 5 + temps.reduce((sum, t) => sum + Math.max(14 - t, 0), 0) / temps.length;
const DAY = 86400000;

// Normal temperature of the city on the days a to b, counted from the first day of the bill (a "2026-04-10" text).
function temps(city, start, a, b) {
  const list = [];
  for (let i = a; i < b; i++) {
    const day = new Date(Date.parse(start) + i * DAY);
    const dayOfYear = Math.round((day - Date.UTC(day.getUTCFullYear(), 0, 1)) / DAY);   // 0 is 1 January
    list.push(MODEL.normal[city][dayOfYear]);
  }
  return list;
}

function inputs(f) {
  const soFar = temps(f.city, f.start, 0, f.days), toCome = temps(f.city, f.start, f.days, f.monthDays);
  const before = temps(f.city, f.start, -30, 0), perDay = f.used / f.days, known = f.lastUnits != null;
  const clip = x => Math.min(1.5, Math.max(-1.5, x));
  return [
    known ? clip(Math.log(f.lastUnits / 30 / perDay)) : 0,
    known ? 1 : 0,
    f.last3 != null ? Math.log(Math.max(f.last3, 0.5) / 3 / perDay) : 0,
    Math.log(heat(toCome) / heat(soFar)),
    Math.log(cold(toCome) / cold(soFar)),
    known ? Math.log(heat(soFar) / heat(before)) : 0,
    known ? Math.log(cold(soFar) / cold(before)) : 0,
    Math.log(perDay * 30 / 300),
  ];
}

// SVM: compare this home with the stored bills. The more alike, the more that bill counts.
function predict(m, x) {
  const scaled = x.map((v, i) => (v - m.mean[i]) / m.scale[i]);
  let sum = m.start;
  m.bills.forEach((bill, n) => {
    const distance = bill.reduce((d, v, i) => d + (v - scaled[i]) ** 2, 0);
    sum += m.weights[n] * Math.exp(-m.gamma * distance);
  });
  return sum;
}

// The check days around this day and their shares. Day 12 is 60% day 10 and 40% day 15.
function between(days) {
  const all = MODEL.checkDays, day = Math.min(Math.max(days, all[0]), all[all.length - 1]);
  const low = Math.max(...all.filter(k => k <= day)), high = Math.min(...all.filter(k => k >= day));
  const share = high > low ? (day - low) / (high - low) : 0;
  return [[low, 1 - share], [high, share]];
}

function bill(units, isProtected, kw) {
  units = Math.round(units);
  if (isProtected && units <= MODEL.limit) {
    const [first, second] = MODEL.protected, cheap = Math.min(units, first[0]);
    const slab = units <= first[0] ? first : second;
    return cheap * first[1] + (units - cheap) * slab[1] + slab[2] * kw;
  }
  const slab = MODEL.unprotected.find(s => s[0] === null || units <= s[0]);              // null: no upper end
  return units * slab[1] + slab[2] * kw;
}

// All lines of the printed bill in rupees. The total is what the family pays.
function billLines(units, isProtected, kw) {
  units = Math.round(units);
  const energy = bill(units, isProtected, 0), surcharge = MODEL.surcharge[isProtected && units <= MODEL.limit ? "protected" : "other"];
  const out = { energy, fixed: bill(units, isProtected, kw) - energy, surcharge: units * surcharge, quarter: units * MODEL.quarter, fuel: units * MODEL.fuel };
  out.charges = out.energy + out.fixed + out.surcharge + out.quarter + out.fuel;
  out.gst = out.charges * MODEL.gst;
  return { ...out, total: out.charges + out.gst };
}

function goal(used, expected, isProtected) {
  if (isProtected && used <= MODEL.limit) return MODEL.limit;
  const limits = MODEL.unprotected.map(s => s[0]).filter(end => end !== null && end >= MODEL.limit && end >= used);
  const cheaper = limits.filter(end => end < expected);
  return cheaper.length ? cheaper[cheaper.length - 1] : (limits.length ? limits[0] : null);
}

function estimate(f) {
  const x = inputs(f), mix = between(f.days), left = f.monthDays - f.days;
  const add = pick => mix.reduce((sum, [k, share]) => sum + (share ? share * pick(MODEL.days[k]) : 0), 0);
  const rest = f.used / f.days * Math.exp(add(m => predict(m, x))) * left;
  const units = f.used + rest, low = f.used + rest * add(m => m.low), high = f.used + rest * add(m => m.high);
  const limit = goal(f.used, units, f.isProtected);
  return {
    units, low, high, limit,
    bill: bill(units, f.isProtected, f.kw),
    billLow: bill(low, f.isProtected, f.kw), billHigh: bill(high, f.isProtected, f.kw),
    pay: billLines(units, f.isProtected, f.kw).total,
    payLow: billLines(low, f.isProtected, f.kw).total, payHigh: billLines(high, f.isProtected, f.kw).total,
    answer: limit === null ? null : high <= limit ? "safe" : low > limit ? "will cross" : "may cross",
    perDayNow: f.used / f.days,
    perDaySafe: limit === null ? null : Math.max(0, limit - f.used) / (left + MODEL.lateDays),
  };
}
