"""Phase 3 post collection (protocol section 9, steps 1 and 2).

Pulls each pilot writer's posts dated release - 7 to release + 14 days for each
pilot launch, keeps the ones that name the model, and writes plain text plus an
index. Run on GitHub Actions; output goes to a workflow artifact, never to the
repository, because it holds the writers' full post text.

    python -m study.collect pilot/pilot.json out/
"""
import csv
import html
import json
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

import requests

UA = "commentator-study/1.0 (research pilot; one request at a time)"
S = requests.Session()
S.headers["User-Agent"] = UA


LAST = {}


def get(url, params=None, tries=4):
    for k in range(tries):
        try:
            r = S.get(url, params=params, timeout=60)
            LAST["status"] = r.status_code
            LAST["body"] = r.text[:200].replace("\n", " ")
            if r.status_code == 200:
                return r
            if r.status_code in (401, 403, 404):
                return None
        except requests.RequestException as e:
            LAST["status"], LAST["body"] = "error", str(e)[:200]
        time.sleep(2 ** k)
    return None


class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "blockquote", "tr", "pre"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0
        self.quote = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "blockquote":
            self.quote += 1
            self.out.append("\n> ")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
        if tag == "blockquote":
            self.quote -= 1
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data.replace("\n", " ") if not self.quote else data.replace("\n", "\n> "))


def to_text(fragment: str) -> str:
    p = _Text()
    p.feed(fragment or "")
    t = html.unescape("".join(p.out))
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


_ARCHIVE = {}


def substack_posts(host, start, end, log):
    """Archive listing (fetched once per host, newest first), then full posts in the window."""
    if host not in _ARCHIVE:
        _ARCHIVE[host] = _archive(host, log)
    out = [p for p in _ARCHIVE[host] if start <= (p.get("post_date") or "")[:10] <= end]
    return _full_posts(host, out, log)


def _archive(host, log, earliest="2025-01-01"):
    out, offset = [], 0
    while True:
        r = get(f"https://{host}/api/v1/archive", {"sort": "new", "offset": offset, "limit": 12})
        if r is None:
            log.append(f"{host}: archive request failed at offset {offset} (status {LAST.get('status')}: {LAST.get('body')})")
            break
        batch = r.json()
        if not batch:
            break
        out.extend(batch)
        if min((p.get("post_date") or "9")[:10] for p in batch) < earliest:
            break
        offset += len(batch)
        time.sleep(1)
    log.append(f"{host}: archive listing has {len(out)} posts back to {min((p.get('post_date') or '9')[:10] for p in out) if out else '-'}")
    return out


def _full_posts(host, out, log):
    full = []
    for p in out:
        r = get(f"https://{host}/api/v1/posts/{p['slug']}")
        time.sleep(1)
        if r is None:
            log.append(f"{host}: post {p['slug']} not fetched")
            continue
        j = r.json()
        full.append({"url": j.get("canonical_url") or f"https://{host}/p/{p['slug']}", "title": j.get("title", ""),
                     "published": j.get("post_date", ""), "updated": j.get("updated_at", ""),
                     "audience": j.get("audience", ""), "text": to_text(j.get("body_html") or "")})
    return full


def willison_posts(start, end, log):
    """Entries, link posts and quotations from the blog's public Datasette mirror."""
    base = "https://datasette.simonwillison.net/simonwillisonblog/{t}.json"
    specs = {"blog_entry": ("title", "body"), "blog_blogmark": ("link_title", "commentary"),
             "blog_quotation": ("source", "quotation")}
    out = []
    for table, (tcol, bcol) in specs.items():
        r = get(base.format(t=table), {"_shape": "array", "_size": "max", "created__gte": start,
                                       "created__lte": end + "T23:59:59", "_sort": "created"})
        if r is None:
            log.append(f"willison datasette {table}: request failed")
            continue
        rows = r.json()
        log.append(f"willison datasette {table}: {len(rows)} rows")
        for x in rows:
            created = str(x.get("created", ""))
            d = datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None
            slug = x.get("slug", "")
            url = (f"https://simonwillison.net/{d.year}/{d.strftime('%b')}/{d.day}/{slug}/" if d and slug else "")
            body = str(x.get(bcol) or "")
            if table == "blog_blogmark":
                body = f"[link: {x.get('link_url', '')}]\n" + body
            if table == "blog_quotation":
                body = f"[quotation, not the writer's own words]\n{body}"
            out.append({"url": url, "title": str(x.get(tcol) or ""), "published": created, "updated": "",
                        "audience": "everyone", "text": to_text(body) if "<" in body else body,
                        "kind": table})
    return out


def wayback(url, when):
    r = get("https://archive.org/wayback/available", {"url": url, "timestamp": when.replace("-", "")[:8]})
    try:
        snap = r.json()["archived_snapshots"]["closest"]
        return snap["timestamp"] if snap.get("available") else ""
    except Exception:
        return ""


def matches(text, launch):
    t = text.lower()
    if launch.get("require_any") and not any(w in t for w in launch["require_any"]):
        return []
    hits = []
    for k in launch["keywords"]:
        pat = r"(?<![\w.])" + re.escape(k) + r"(?![\w])" if len(k) <= 3 else re.escape(k)
        n = len(re.findall(pat, t))
        if n:
            hits.append(f"{k}:{n}")
    return hits


def main(cfg_path, out_dir):
    cfg = json.loads(Path(cfg_path).read_text())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    before, after = cfg["window_days_before"], cfg["window_days_after"]
    windows = {L["launch_id"]: ((date.fromisoformat(L["release_date"]) - timedelta(days=before)).isoformat(),
                                (date.fromisoformat(L["release_date"]) + timedelta(days=after)).isoformat())
               for L in cfg["launches"]}
    lo, hi = min(w[0] for w in windows.values()), max(w[1] for w in windows.values())
    log, rows = [], []
    for W in cfg["writers"]:
        posts = []
        for L in cfg["launches"]:
            s, e = windows[L["launch_id"]]
            got = substack_posts(W["host"], s, e, log) if W["kind"] == "substack" else willison_posts(s, e, log)
            log.append(f"{W['id']} {L['launch_id']}: {len(got)} posts in window")
            for p in got:
                hits = matches(p["title"] + "\n" + p["text"], L)
                rec = {"writer_id": W["id"], "launch_id": L["launch_id"], "window_start": s, "window_end": e,
                       "url": p["url"], "title": p["title"], "published": p["published"], "updated": p["updated"],
                       "audience": p["audience"], "kind": p.get("kind", "post"), "chars": len(p["text"]),
                       "keyword_hits": " ".join(hits), "kept": bool(hits), "wayback": "", "file": ""}
                if hits:
                    rec["wayback"] = wayback(p["url"], e) if p["url"] else ""
                    name = re.sub(r"[^a-z0-9]+", "-", (p["published"][:10] + "-" + p["title"]).lower())[:90].strip("-")
                    f = out / W["id"] / L["launch_id"] / f"{name}.txt"
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(f"URL: {p['url']}\nTITLE: {p['title']}\nPUBLISHED: {p['published']}\n"
                                 f"UPDATED: {p['updated']}\nAUDIENCE: {p['audience']}\nWAYBACK: {rec['wayback']}\n\n{p['text']}\n",
                                 encoding="utf-8")
                    rec["file"] = str(f.relative_to(out))
                rows.append(rec)
    with open(out / "index.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["writer_id"])
        w.writeheader()
        w.writerows(rows)
    (out / "collect_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    kept = [r for r in rows if r["kept"]]
    print(f"{len(rows)} posts in windows, {len(kept)} name the model")
    for W in cfg["writers"]:
        print(W["id"], {L["launch_id"]: sum(1 for r in kept if r["writer_id"] == W["id"] and r["launch_id"] == L["launch_id"])
                        for L in cfg["launches"]})
    print("\n".join(log))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
