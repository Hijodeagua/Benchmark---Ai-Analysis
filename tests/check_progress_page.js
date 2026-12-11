// Verification check 5: serve docs/ with a static server, open index.html at 390px wide,
// and confirm it renders status.json with no console errors and no external requests.
// Needs Node with Playwright and a Chromium it can launch. Not part of `make all`.
// Usage: node tests/check_progress_page.js [screenshot.png]
const { chromium } = require("playwright");
const { spawn } = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const http = require("http");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const DOCS = path.join(ROOT, "docs");
const OUT = path.join(ROOT, "reports", "verification", "progress_page.json");
const WIDTH = 390;
const PORT = 8000 + Math.floor(Math.random() * 1000);
const BASE = `http://127.0.0.1:${PORT}`;

function waitForServer(tries = 50) {
  return new Promise((resolve, reject) => {
    const attempt = (n) => {
      http.get(`${BASE}/status.json`, (res) => { res.resume(); resolve(); })
        .on("error", () => (n ? setTimeout(() => attempt(n - 1), 100) : reject(new Error("server did not start"))));
    };
    attempt(tries);
  });
}

(async () => {
  const server = spawn("python3", ["-m", "http.server", String(PORT), "--bind", "127.0.0.1"], { cwd: DOCS, stdio: "ignore" });
  const problems = [];
  let browser;
  const result = { passed: false, viewport_width: WIDTH };
  try {
    await waitForServer();
    const status = JSON.parse(fs.readFileSync(path.join(DOCS, "status.json"), "utf8"));
    browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: WIDTH, height: 844 } });
    const consoleErrors = [], pageErrors = [], requests = [], badResponses = [];
    page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });
    page.on("pageerror", (e) => pageErrors.push(String(e)));
    page.on("request", (r) => requests.push(r.url()));
    page.on("response", (r) => { if (r.status() >= 400) badResponses.push(`${r.status()} ${r.url()}`); });

    await page.goto(`${BASE}/index.html`, { waitUntil: "networkidle" });
    await page.waitForSelector(".phase", { timeout: 5000 });

    const dom = await page.evaluate(() => ({
      phase: document.querySelector(".phase").textContent,
      lists: [...document.querySelectorAll("ul.items")].map((ul) =>
        [...ul.querySelectorAll(":scope > li")].map((li) => ({
          title: li.querySelector(".title").textContent,
          pill: li.querySelector(".pill").textContent,
        }))),
      scrollWidth: document.documentElement.scrollWidth,
      error: !!document.querySelector(".error"),
    }));

    if (dom.error) problems.push("page shows an error box");
    if (dom.phase !== status.phase.label) problems.push("phase label does not match status.json");
    const [reqs, verif, refs] = dom.lists;
    const compare = (shown, expected, what) => {
      if (!shown || shown.length !== expected.length) return problems.push(`${what}: expected ${expected.length} rows`);
      expected.forEach((e, i) => {
        if (shown[i].pill !== e.status || !shown[i].title.includes(e.title)) problems.push(`${what} ${e.id} not rendered as in status.json`);
      });
    };
    compare(reqs, status.requirements, "requirement");
    compare(verif, status.verification, "verification");
    if (status.refinements && status.refinements.length) compare(refs, status.refinements, "refinement");
    if (status.requirements.length !== 10) problems.push("status.json does not list 10 hard requirements");
    if (dom.scrollWidth > WIDTH) problems.push(`horizontal overflow: ${dom.scrollWidth}px`);

    const external = requests.filter((u) => !u.startsWith(BASE + "/"));
    const allowed = (u) => /^\/(index\.html|status\.json|figures\/[\w.-]+\.png)$/.test(new URL(u).pathname);
    const unexpected = requests.filter((u) => u.startsWith(BASE + "/") && !allowed(u));
    if (external.length) problems.push("external requests: " + external.join(", "));
    if (unexpected.length) problems.push("unexpected requests: " + unexpected.join(", "));
    if (consoleErrors.length) problems.push("console errors: " + consoleErrors.join(" | "));
    if (pageErrors.length) problems.push("page errors: " + pageErrors.join(" | "));
    if (badResponses.length) problems.push("failed responses: " + badResponses.join(", "));

    // Every "done" item must point at files that exist.
    const done = status.requirements.concat(status.refinements || []).filter((r) => r.status === "done");
    for (const r of done) {
      if (!r.evidence.length) problems.push(`requirement ${r.id} is done with no evidence files`);
      for (const f of r.evidence) if (!fs.existsSync(path.join(ROOT, f))) problems.push(`requirement ${r.id}: missing ${f}`);
    }

    if (process.argv[2]) await page.screenshot({ path: process.argv[2], fullPage: true });

    Object.assign(result, {
      passed: problems.length === 0,
      console_errors: consoleErrors.length + pageErrors.length,
      external_requests: external.length,
      requests: requests.map((u) => new URL(u).pathname).sort(),
      document_width: dom.scrollWidth,
      done_items_checked: done.length,
      status_updated_at_utc: status.updated_at_utc,
    });
  } catch (err) {
    problems.push(String(err));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
  result.problems = problems;
  result.checked_at_utc = new Date().toISOString().replace(/\.\d+Z$/, "Z");
  result.index_sha256 = crypto.createHash("sha256").update(fs.readFileSync(path.join(DOCS, "index.html"))).digest("hex");
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  fs.writeFileSync(OUT, JSON.stringify(result, null, 2) + "\n");
  console.log(result.passed ? "progress page check passed" : "progress page check FAILED:\n  " + problems.join("\n  "));
  process.exit(result.passed ? 0 : 1);
})();
