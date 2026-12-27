/* Makes video_with_voice.mp4 and video_without_voice.mp4 from story.json (the words) and scenes.html (the pictures), about 7 minutes:
     node electricity/video/make_video.js
   Look at some moments only, without making a video (seconds, separated by spaces):
     node electricity/video/make_video.js look voice 3 12.5 40        or: look silent 3 12.5 40
   Film only some seconds again and keep the other pictures (from second, to second):
     node electricity/video/make_video.js voice 8.5 12
   It uses only what is on the laptop: Node.js, Edge, Python and the video tool of Windows. */
const { execFileSync, spawn } = require("child_process");
const fs = require("fs"), http = require("http"), os = require("os"), path = require("path");

const FPS = 30, HALF_BEAT = 0.3, BROWSERS = 3, HERE = __dirname, ROOT = path.join(HERE, "..", "..");
const WORK = path.resolve(process.env.VIDEO_WORK || path.join(os.tmpdir(), "month_end_video"));
const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", PYTHON = path.join(ROOT, "electricity/.venv/Scripts/python.exe");
const python = (...args) => execFileSync(PYTHON, args, { stdio: "inherit" });

// Every line starts on the beat of the music (100 beats a minute), so every cut falls on a beat too.
function times(story, silent) {
  let t = 0;
  return story.map((line, i) => {
    const from = t, last = i === story.length - 1;
    if (silent) { t = from + line.beats * 2 * HALF_BEAT; return { ...line, from, start: from, end: t - 0.15, to: t }; }
    const wav = fs.readFileSync(path.join(HERE, "voice", line.id + ".wav")), long = (wav.length - 44) / 2 / wav.readUInt32LE(24);
    const pause = last ? 3 : { one: 0.45, perfect: 0.35, cross: 0.3, late: 0.25, phone: 0.25 }[line.id] ?? 0.05;
    t = Math.ceil((from + long + pause) / HALF_BEAT - 0.01) * HALF_BEAT;
    return { ...line, from, start: from, end: from + long - 0.1, to: t, pieces: pieces(line.show, wav, long - 0.1) };
  });
}

// The seconds at which the next piece of a caption comes: first by the length of the text, then moved to a real pause of the voice.
function pieces(show, wav, end) {
  const parts = show.split(" | ").map(x => x.length + 4), sum = parts.reduce((a, b) => a + b), rate = wav.readUInt32LE(24), n = rate / 100, pauses = [];
  let quiet = 0, place = 0;
  for (let i = 0; 44 + (i + 1) * n * 2 <= wav.length; i++) {
    let power = 0;
    for (let j = 0; j < n; j++) power += (wav.readInt16LE(44 + (i * n + j) * 2) / 32768) ** 2;
    if (Math.sqrt(power / n) < 0.02) quiet++; else { if (quiet > 4 && i > quiet) pauses.push([i / 100, quiet / 100]); quiet = 0; }
  }
  return parts.map(x => { const guess = place; place += x / sum * end; const best = pauses.map(([to, long]) => [long - 0.7 * Math.abs(to - guess), to]).sort((a, b) => b[0] - a[0])[0]; return guess && best?.[0] > 0 ? best[1] : guess; });
}

async function browser(port, name) {
  const edge = spawn(EDGE, ["--headless=new", "--remote-debugging-port=0", "--user-data-dir=" + path.join(WORK, "edge_" + name), "--hide-scrollbars", "--mute-audio", "--window-size=1920,1080", "about:blank"]);
  const address = await new Promise((ok, no) => { let text = ""; edge.stderr.on("data", d => { text += d; const m = text.match(/ws:\/\/\S+/); if (m) ok(m[0]); }); edge.on("exit", () => no(new Error("Edge did not start"))); });
  const tab = (await (await fetch(`http://${new URL(address).host}/json/list`)).json()).find(p => p.type === "page");
  const socket = new WebSocket(tab.webSocketDebuggerUrl), waiting = new Map();
  let id = 0;
  await new Promise(ok => { socket.onopen = ok; });
  socket.onmessage = m => { const r = JSON.parse(m.data); if (waiting.has(r.id)) { waiting.get(r.id)(r); waiting.delete(r.id); } };
  const send = (method, params = {}) => new Promise((ok, no) => { waiting.set(++id, r => r.error ? no(new Error(r.error.message)) : ok(r.result)); socket.send(JSON.stringify({ id, method, params })); });
  const run = async code => { const r = await send("Runtime.evaluate", { expression: code, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: `http://localhost:${port}/electricity/video/scenes.html` });
  while (!await run("document.readyState === 'complete' && typeof seek === 'function' && !!inPage('form')")) await new Promise(ok => setTimeout(ok, 100));
  return { run, picture: async () => Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 92 })).data, "base64"), close: () => send("Browser.close").catch(() => {}) };
}

async function film(port, name, look, piece) {
  const silent = name === "silent", folder = path.join(WORK, name), began = Date.now();
  fs.mkdirSync(folder, { recursive: true });
  const story = times(JSON.parse(fs.readFileSync(path.join(HERE, "story.json"), "utf8")), silent), seconds = story.at(-1).to, count = Math.round(seconds * FPS);
  const open = async part => { const b = await browser(port, name + part); b.plan = await b.run(`start(${JSON.stringify(story)}, ${silent})`); return b; };
  const save = page => fs.writeFileSync(path.join(folder, "plan.json"), JSON.stringify({ fps: FPS, seconds, silent, story, ...page.plan }));
  if (look) {
    const page = await open("look"); save(page);
    for (const t of look) { await page.run(`seek(${t})`); fs.writeFileSync(path.join(folder, `look_${t.toFixed(2).padStart(6, "0")}.jpg`), await page.picture()); }
    await page.close();
    return console.log(`${look.length} pictures are in ${folder}. ${seconds.toFixed(1)} seconds: ` + story.map(l => `${l.id} ${l.from.toFixed(1)}`).join(", "));
  }
  const [a, b] = piece.length ? piece.map(t => Math.min(count, Math.round(t * FPS))) : [0, count];
  await Promise.all(Array.from({ length: BROWSERS }, async (_, part) => {                               // every browser films its own piece
    const page = await open(part), first = a + Math.round((b - a) * part / BROWSERS), end = a + Math.round((b - a) * (part + 1) / BROWSERS);
    if (!part) save(page);
    for (let i = first; i < end; i++) { await page.run(`seek(${i / FPS})`); fs.writeFileSync(path.join(folder, `f${i}.jpg`), await page.picture()); }
    await page.close();
  }));
  console.log(`${name}: ${b - a} of ${count} pictures, ${seconds.toFixed(1)} seconds of video, filmed in ${Math.round((Date.now() - began) / 1000)} seconds`);
  python(path.join(HERE, "sound.py"), folder);
  python(path.join(HERE, "join.py"), folder);
  const out = path.join(HERE, silent ? "video_without_voice.mp4" : "video_with_voice.mp4");
  console.log(execFileSync("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path.join(HERE, "to_mp4.ps1"), "-From", path.join(folder, "video.avi"), "-To", out], { encoding: "utf8" }).trim());
}

async function main() {
  const kinds = { ".html": "text/html; charset=utf-8", ".js": "text/javascript" };
  const server = http.createServer((q, a) => { const f = path.join(ROOT, path.normalize(decodeURIComponent(q.url.split("?")[0]))); fs.readFile(f, (e, d) => { a.writeHead(e ? 404 : 200, { "Content-Type": kinds[path.extname(f)] || "application/octet-stream" }); a.end(d); }); });
  await new Promise(ok => server.listen(0, "127.0.0.1", ok));
  const [what, ...rest] = process.argv.slice(2), port = server.address().port;
  if (what === "look") await film(port, rest[0], rest.slice(1).map(Number));
  else for (const name of what ? [what] : ["voice", "silent"]) await film(port, name, null, rest.map(Number));
  server.close();
}
main().catch(e => { console.error(e); process.exit(1); });
