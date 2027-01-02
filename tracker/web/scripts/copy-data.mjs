// Copies the pipeline outputs into web/public/data so the static export serves them.
import { cpSync, existsSync, mkdirSync } from "node:fs";
const src = new URL("../../public/data/", import.meta.url);
const dst = new URL("../public/data/", import.meta.url);
mkdirSync(dst, { recursive: true });
for (const f of ["latest.json", "changes.json"]) {
  const from = new URL(f, src);
  if (!existsSync(from)) { console.error(`missing ${from.pathname}: run the pipeline first`); process.exit(1); }
  cpSync(from, new URL(f, dst));
}
console.log("copied latest.json and changes.json");
