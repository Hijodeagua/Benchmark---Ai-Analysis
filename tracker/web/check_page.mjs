// Verification check 4 and 5: render the static export at 390px wide, fail on any console
// error or any request that is not to the page's own origin, and check that the tier table
// shows what latest.json says. Usage: node web/check_page.mjs  (after `npm run build`)
import { createRequire } from "node:module";
import { createServer } from "node:http";
import { readFileSync, existsSync, statSync } from "node:fs";
import { extname, join } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const OUT = fileURLToPath(new URL("./out/", import.meta.url));
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".txt": "text/plain", ".ico": "image/x-icon", ".svg": "image/svg+xml", ".woff2": "font/woff2" };

const server = createServer((req, res) => {
  let p = join(OUT, decodeURIComponent(req.url.split("?")[0]));
  if (existsSync(p) && statSync(p).isDirectory()) p = join(p, "index.html");
  if (!existsSync(p)) { res.writeHead(404); return res.end("not found"); }
  res.writeHead(200, { "content-type": TYPES[extname(p)] || "application/octet-stream" });
  res.end(readFileSync(p));
}).listen(0);
const origin = `http://127.0.0.1:${server.address().port}`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
const errors = [], foreign = [], jsonReqs = [];
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
page.on("pageerror", (e) => errors.push(String(e)));
page.on("request", (r) => {
  const u = r.url();
  if (!u.startsWith(origin)) foreign.push(u);
  else if (u.endsWith(".json")) jsonReqs.push(u.slice(origin.length));
});
await page.goto(origin + "/", { waitUntil: "networkidle" });
await page.waitForSelector("table.tiertable");

const latest = JSON.parse(readFileSync(join(OUT, "data/latest.json"), "utf8"));
const coding = latest.domains.find((d) => d.id === "coding");
const want = coding.entries.slice(0, 5).map((e) => latest.models[e.model_id].name);
const got = await page.$$eval("table.tiertable tbody tr:not(.tierhead) td:first-child", (tds) => tds.slice(0, 5).map((t) => t.textContent.replace(/ \*$/, "")));
const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
await page.screenshot({ path: fileURLToPath(new URL("../reports/page_390.png", import.meta.url)), fullPage: true });

// exercise every active domain tab so each chart renders at least once
for (const d of latest.domains.filter((d) => d.status === "active" && d.feeds_with_data.length > 0)) {
  await page.click(`.tabs button:has-text("${d.name}")`);
  await page.waitForTimeout(150);
}
await browser.close();
server.close();

const result = {
  console_errors: errors, foreign_requests: foreign, json_requests: [...new Set(jsonReqs)],
  table_matches_latest: JSON.stringify(want) === JSON.stringify(got), want, got, horizontal_overflow_px: overflow,
};
console.log(JSON.stringify(result, null, 1));
const ok = !errors.length && !foreign.length && result.table_matches_latest && overflow <= 0;
console.log(ok ? "PAGE CHECK PASS" : "PAGE CHECK FAIL");
process.exit(ok ? 0 : 1);
