#!/usr/bin/env python3
"""Sync public GitHub repos for GITHUB_USER into career/projects.yaml.

- Keeps manual `featured` flags and `summary` overrides for existing repos.
- Refreshes an auto-generated GitHub index section inside career/master.md.
- Never touches career/facts.yaml or any resume files.
Run: .venv\\Scripts\\python.exe tools\\sync_github.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CAREER = ROOT / "career"
PROJECTS_FILE = CAREER / "projects.yaml"
MASTER_FILE = CAREER / "master.md"
USER = os.environ.get("GITHUB_USER", "").strip()

START_MARK = "<!-- github-projects:start -->"
END_MARK = "<!-- github-projects:end -->"


def api(url: str, raw: bool = False):
    headers = {
        "User-Agent": "career-knowledge-base-sync",
        "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
        return data.decode("utf-8", errors="replace") if raw else json.loads(data)


def fetch_repos() -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        batch = api(
            f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&sort=pushed"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def readme_summary(repo: str, branch: str | None) -> str:
    for ref in [branch, "main", "master"]:
        if not ref:
            continue
        try:
            text = api(
                f"https://api.github.com/repos/{USER}/{repo}/readme?ref={ref}", raw=True
            )
        except urllib.error.HTTPError:
            continue
        lines = []
        for line in text.splitlines():
            s = line.strip()
            if not s or s.startswith(("#", "!", "[!", "<", "---", "```", "|")):
                continue
            s = s.replace("**", "").replace("`", "")
            lines.append(s)
            if sum(len(x) for x in lines) > 220:
                break
        if lines:
            out = " ".join(lines)
            return (out[:280] + "…") if len(out) > 280 else out
    return ""


def clean_topics(raw: list) -> list[str]:
    return sorted({str(t).strip().lower() for t in (raw or []) if str(t).strip()})


def plain(text: str) -> str:
    out = (text or "").replace("**", "").replace("__", "").replace("`", "")
    out = out.replace("\u2014", " - ").replace("\u2013", " - ")
    return " ".join(out.split())


def load_existing() -> dict[str, dict]:
    if not PROJECTS_FILE.exists():
        return {}
    data = yaml.safe_load(PROJECTS_FILE.read_text(encoding="utf-8")) or {}
    return {p.get("name"): p for p in data.get("projects", []) if isinstance(p, dict)}


def sync():
    old = load_existing()
    repos = fetch_repos()
    out = []
    for r in sorted(repos, key=lambda x: x.get("pushed_at") or "", reverse=True):
        name = r["name"]
        prev = old.get(name, {})
        topics = clean_topics(r.get("topics"))
        desc = plain(r.get("description") or "")
        branch = r.get("default_branch")
        manual_summary = bool(prev.get("summary_manual"))
        if manual_summary and prev.get("summary"):
            summary = plain(prev["summary"])
        else:
            summary = desc or readme_summary(name, branch)
        if summary and not summary.endswith(("…", ".", "!", "?")):
            summary += "."
        out.append(
            {
                "name": name,
                "title": prev.get("title") or "",
                "url": r.get("html_url"),
                "summary": summary,
                "summary_manual": manual_summary,
                "description": desc,
                "topics": topics,
                "stack": prev.get("stack") or [],
                "bullets": prev.get("bullets") or [],
                "language": r.get("language"),
                "stars": r.get("stargazers_count", 0),
                "forked": bool(r.get("fork")),
                "homepage": r.get("homepage") or "",
                "created": (r.get("created_at") or "")[:10],
                "pushed": (r.get("pushed_at") or "")[:10],
                "featured": bool(prev.get("featured", False)),
                "cv_order": prev.get("cv_order") or 0,
                "category": prev.get("category") or "",
            }
        )

    # preserve manually tracked projects that are not GitHub repos (none expected
    # yet, but keep entries that referenced a repo deleted/renamed)
    seen = {p["name"] for p in out}
    for name, prev in old.items():
        if name not in seen and prev.get("archived"):
            out.append(prev)

    payload = {
        "username": USER,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": f"https://api.github.com/users/{USER}/repos",
        "count": len(out),
        "projects": out,
    }
    PROJECTS_FILE.write_text(
        yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=100),
        encoding="utf-8",
    )
    update_master_index(out)
    new_names = [p["name"] for p in out if p["name"] not in old]
    return out, new_names


def update_master_index(projects: list[dict]) -> None:
    if not MASTER_FILE.exists():
        return
    lines = ["### GitHub project index (auto-generated by tools/sync_github.py)", ""]
    for p in projects:
        flag = " · **featured**" if p.get("featured") else ""
        topics = (" - " + ", ".join(p["topics"])) if p.get("topics") else ""
        summary = p.get("summary") or "_(add a description on GitHub)_"
        lang = f" · {p['language']}" if p.get("language") else ""
        fork = " · fork" if p.get("forked") else ""
        lines.append(f"- `{p['name']}`{lang}{fork} - {summary}{topics}{flag} · [repo]({p['url']})")
    lines.append("")
    block = START_MARK + "\n" + "\n".join(lines) + END_MARK

    text = MASTER_FILE.read_text(encoding="utf-8")
    if START_MARK in text and END_MARK in text:
        pre = text.split(START_MARK)[0]
        post = text.split(END_MARK, 1)[1]
        text = pre + block + post
    else:
        anchor = "\n## Skills\n"
        if anchor in text:
            text = text.replace(anchor, "\n" + block + "\n" + anchor, 1)
        else:
            text = text.rstrip() + "\n\n" + block + "\n"
    MASTER_FILE.write_text(text, encoding="utf-8")


def main() -> int:
    if not USER:
        print("Set GITHUB_USER to your GitHub username first, e.g. env var GITHUB_USER=octocat", file=sys.stderr)
        return 2
    try:
        projects, new_names = sync()
    except Exception as exc:  # noqa: BLE001
        print(f"GitHub sync failed: {exc}", file=sys.stderr)
        return 1
    print(f"Synced {len(projects)} repo(s) -> {PROJECTS_FILE}")
    if new_names:
        print("New repos:", ", ".join(new_names))
    else:
        print("No new repos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
