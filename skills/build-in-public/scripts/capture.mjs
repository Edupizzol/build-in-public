#!/usr/bin/env node
/* Take screenshots, or record a short clip, of a page that is really running.

   node capture.mjs URL --out DIR [--steps FILE] [--video NAME] [--size 1280x720]

FILE is a JSON list. Each step has one of these:
   {"wait": 1000}                 milliseconds
   {"waitFor": "css selector"}    until it is visible, up to 20 seconds
   {"click": "css selector"}      or {"clickText": "Run"} for a button or link
   {"type": ["css selector", "text"]}
   {"scroll": 400}                pixels, smoothly
   {"goto": "URL"}
   {"shot": "name"}               saves DIR/name.png
Without steps it takes one screenshot. --video records all the steps, up to a
minute, as DIR/NAME.mp4.

It starts its own Chromium with an empty profile and no window, so no other
tab, sign-in or notification can appear, and stops only that one. It needs
Chromium or Chrome and Node 22 or later, plus ffmpeg for video. Nothing is
installed. The page text goes beside each file, for media.py to check. */
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";

const MIN_FREE_MB = 600, MAX_VIDEO_MS = 60_000, MAX_RUN_MS = 110_000, SCALE = 1.5;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fail = (message) => { throw new Error(message); };
let browser, profile, frames;

// Its own process group, so Chromium's helpers stop with it and nothing else does.
function stopBrowser() {
  try { if (browser?.pid) process.kill(-browser.pid, "SIGKILL"); } catch { /* already gone */ }
}

function cleanUp() {
  stopBrowser();
  for (const folder of [profile, frames]) {
    if (folder) rmSync(folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
  }
}

function checkMemory() {
  if (!existsSync("/proc/meminfo")) return;
  const free = Number(/MemAvailable:\s+(\d+)/.exec(readFileSync("/proc/meminfo", "utf8"))[1]) / 1024;
  if (free < MIN_FREE_MB) {
    fail(`only ${Math.round(free)} MB of memory is free, and a capture needs ${MIN_FREE_MB}. ` +
         "Ask the user to close something, or for an image of their own");
  }
}

async function openBrowser(width, height) {
  const names = ["chromium", "chromium-browser", "google-chrome-stable", "google-chrome"];
  const program = names.find((n) => spawnSync("which", [n]).status === 0) ??
    fail("Chromium or Chrome isn't installed");
  profile = mkdtempSync(join(tmpdir(), "capture-profile-"));
  browser = spawn(program, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
    `--window-size=${width},${height}`, "--no-first-run", "--disable-extensions", "--disable-sync",
    "--mute-audio", "--hide-scrollbars", "--renderer-process-limit=1", `--force-device-scale-factor=${SCALE}`, "about:blank"], { stdio: "ignore", detached: true });
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 150 && !existsSync(portFile); i++) await sleep(100);
  if (!existsSync(portFile)) fail("Chromium didn't start");
  await sleep(100);
  const port = readFileSync(portFile, "utf8").split("\n")[0];
  const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  return connect(pages.find((p) => p.type === "page").webSocketDebuggerUrl);
}

async function connect(url) {
  const socket = new WebSocket(url), waiting = new Map(), listeners = {};
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let last = 0;
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    if (message.id) {
      const { resolve, reject } = waiting.get(message.id);
      waiting.delete(message.id);
      message.error ? reject(new Error(message.error.message)) : resolve(message.result);
    } else listeners[message.method]?.(message.params);
  };
  return {
    on: (method, run) => { listeners[method] = run; },
    send: (method, params = {}) => new Promise((resolve, reject) => {
      waiting.set(++last, { resolve, reject });
      socket.send(JSON.stringify({ id: last, method, params }));
    }),
  };
}

// Runs in the page: the text and field values inside the visible area.
function visibleText() {
  const inside = (r) => r.width && r.height && r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth;
  const found = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode, range = document.createRange();
    range.selectNodeContents(node);
    if (node.data.trim() && node.parentElement.checkVisibility({ visibilityProperty: true }) &&
        inside(range.getBoundingClientRect())) found.push(node.data.trim());
  }
  for (const field of document.querySelectorAll("input:not([type=password]), textarea, select")) {
    if (field.value && inside(field.getBoundingClientRect())) found.push(field.value);
  }
  return found.join("\n");
}

async function main() {
  const { values, positionals } = parseArgs({ allowPositionals: true, options: {
    out: { type: "string" }, steps: { type: "string" }, video: { type: "string" },
    size: { type: "string", default: "1280x720" } } });
  const size = /^(\d{3,4})x(\d{3,4})$/.exec(values.size) ?? fail("--size must look like 1280x720");
  const [width, height] = size.slice(1).map(Number);
  if (positionals.length !== 1 || !values.out) fail("give one URL and --out DIR");
  const address = (url) => /^(https?|file):\/\//.test(url) ? url : fail(`not a page address: ${url}`);
  const fileName = (name) => /^[\w-]+$/.test(name) ? name : fail(`use letters, digits and - in the name: ${name}`);
  const steps = values.steps ? JSON.parse(readFileSync(values.steps, "utf8")) : [{ wait: 1500 }, { shot: "screen" }];
  if (values.video) {
    fileName(values.video);
    if (spawnSync("ffmpeg", ["-version"]).status !== 0) fail("ffmpeg isn't installed, so no video");
  }
  checkMemory();
  mkdirSync(values.out, { recursive: true, mode: 0o700 });
  const page = await openBrowser(width, height);
  const { send, on } = page;

  const failed = new Set(), texts = new Set();
  on("Runtime.exceptionThrown", (e) => failed.add(`script error: ${e.exceptionDetails.exception?.description?.split("\n")[0] ?? e.exceptionDetails.text}`));
  on("Network.responseReceived", ({ response }) => { if (response.status >= 400) failed.add(`HTTP ${response.status}: ${response.url.split("?")[0]}`); });
  on("Page.javascriptDialogOpening", () => send("Page.handleJavaScriptDialog", { accept: false }));
  for (const domain of ["Page", "Runtime", "Network"]) await send(`${domain}.enable`);
  await send("Browser.setDownloadBehavior", { behavior: "deny" });
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: SCALE, mobile: false });

  const evaluate = async (expression) => {
    const { result, exceptionDetails } = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (exceptionDetails) fail(exceptionDetails.exception?.description ?? exceptionDetails.text);
    return result.value;
  };
  const note = async () => { const text = await evaluate(`(${visibleText})()`).catch(() => ""); texts.add(text); return text; };
  const save = (path, bytes, text) => {
    writeFileSync(path, bytes, { mode: 0o600 });
    describe(path, bytes, text);
  };
  const describe = (path, bytes, text) => {
    writeFileSync(`${path}.json`, JSON.stringify({ sha256: createHash("sha256").update(bytes).digest("hex"), text }), { mode: 0o600 });
    console.log(path);
  };
  const go = async (url) => {
    const loaded = new Promise((resolve) => on("Page.loadEventFired", resolve));
    const { errorText } = await send("Page.navigate", { url: address(url) });
    if (errorText) fail(`could not open ${url}: ${errorText}`);
    await Promise.race([loaded, sleep(20_000)]);
  };
  const spot = async (find, what) => {
    for (let i = 0; i < 100; i++) {
      const at = await evaluate(`(() => { const e = ${find}; if (!e || !e.checkVisibility()) return null;
        e.scrollIntoViewIfNeeded(); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`);
      if (at) return at;
      await sleep(200);
    }
    return fail(`not found on the page: ${what}`);
  };
  const css = (selector) => `document.querySelector(${JSON.stringify(selector)})`;
  const press = async ([x, y]) => {
    for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) {
      await send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" ? "none" : "left", clickCount: 1 });
    }
    await sleep(300);
  };
  const actions = {
    wait: (ms) => sleep(Math.min(ms, MAX_VIDEO_MS)),
    waitFor: (selector) => spot(css(selector), selector),
    click: async (selector) => press(await spot(css(selector), selector)),
    clickText: async (text) => press(await spot(`[...document.querySelectorAll("button, a, [role=button], [role=tab], summary, label")].find((e) => e.innerText.trim() === ${JSON.stringify(text)})`, text)),
    type: async ([selector, text]) => {
      await actions.click(selector);
      for (const letter of text) { await send("Input.insertText", { text: letter }); await sleep(40); }
    },
    scroll: async (pixels) => { await evaluate(`scrollBy({ top: ${Number(pixels)}, behavior: "smooth" })`); await sleep(800); },
    goto: go,
    shot: async (name) => {
      const { data } = await send("Page.captureScreenshot", { format: "png" });
      save(join(values.out, `${fileName(name)}.png`), Buffer.from(data, "base64"), await note());
    },
  };
  for (const step of steps) {
    const keys = Object.keys(step);
    if (keys.length !== 1 || !Object.hasOwn(actions, keys[0])) fail(`unknown step: ${JSON.stringify(step)}`);
  }

  await go(positionals[0]);
  const shown = [];
  let watching;
  const start = Date.now();
  if (values.video) {
    await sleep(500);
    frames = mkdtempSync(join(tmpdir(), "capture-frames-"));
    on("Page.screencastFrame", ({ data, sessionId }) => {
      if (Date.now() - start < MAX_VIDEO_MS) {
        const file = join(frames, `${String(shown.length).padStart(5, "0")}.jpg`);
        writeFileSync(file, Buffer.from(data, "base64"));
        shown.push({ file, at: Date.now() });
      }
      send("Page.screencastFrameAck", { sessionId }).catch(() => {});
    });
    await send("Page.startScreencast", { format: "jpeg", quality: 90, maxWidth: width * SCALE, maxHeight: height * SCALE, everyNthFrame: 2 });
    watching = setInterval(note, 1000);
  }
  for (const step of steps) for (const [name, value] of Object.entries(step)) await actions[name](value);

  if (values.video) {
    clearInterval(watching);
    await note();
    const end = Math.min(Date.now(), start + MAX_VIDEO_MS);
    await send("Page.stopScreencast");
    if (!shown.length) fail("nothing was recorded");
    // Chromium sends a frame only when something changes, so each one keeps its own time.
    const list = shown.map(({ file, at }, i) =>
      `file '${file}'\nduration ${Math.max(((shown[i + 1]?.at ?? end) - at) / 1000, 0.01).toFixed(3)}`);
    writeFileSync(join(frames, "list.txt"), `${list.join("\n")}\nfile '${shown.at(-1).file}'\n`);
    stopBrowser(); // free the memory before encoding
    const target = join(values.out, `${values.video}.mp4`);
    const made = spawnSync("ffmpeg", ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", join(frames, "list.txt"),
      "-vf", "fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
      "-crf", "18", "-threads", "2", "-movflags", "+faststart", target], { encoding: "utf8" });
    if (made.status !== 0) fail(`ffmpeg: ${made.stderr}`);
    describe(target, readFileSync(target), [...texts].join("\n"));
  }
  for (const problem of failed) console.log(`the page reported: ${problem}`);
}

for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => { cleanUp(); process.exit(1); });
process.on("exit", cleanUp);
setTimeout(() => { console.error("could not capture: it took too long"); process.exit(1); }, MAX_RUN_MS).unref();
main().then(() => process.exit(0), (error) => { console.error(`could not capture: ${error.message}`); process.exit(1); });
