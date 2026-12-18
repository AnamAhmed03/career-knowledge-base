#!/usr/bin/env python3
"""Render the master ATS-friendly CV (Markdown) from the career KB.

Reads:  career/facts.yaml, career/projects.yaml, career/contact.yaml
Writes: output/cv.md
Run:    .venv\\Scripts\\python.exe tools\\render_cv.py
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CAREER = ROOT / "career"
OUT = ROOT / "output" / "cv.md"

MONTHS = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun",
    "07": "Jul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
}

SKILL_LABELS = {
    "languages": "Languages",
    "ml_and_analytics": "ML & Analytics",
    "genai_and_automation": "GenAI & Automation",
    "frameworks_and_tools": "Frameworks & Tools",
    "cloud_and_data": "Cloud & Data Engineering",
    "bi_and_visualization": "BI & Visualization",
}


def split_sentences(text: str) -> list[str]:
    text = one_line(text)
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [x for x in parts if x]


def one_line(text: str) -> str:
    return " ".join((text or "").split())


def fmt_date(value) -> str:
    s = str(value).strip()
    if s.lower() == "present":
        return "Present"
    m = re.fullmatch(r"(\d{4})-(\d{2})", s)
    if m:
        return f"{MONTHS.get(m.group(2), m.group(2))} {m.group(1)}"
    return s


def fmt_range(start, end) -> str:
    return f"{fmt_date(start)} - {fmt_date(end)}"


def pretty_repo(name: str) -> str:
    words = re.split(r"[-_]+", name)
    keep = {"ai", "sql", "ci", "cd", "llm", "ml", "api"}
    out = []
    for w in words:
        if not w:
            continue
        out.append(w.upper() if w.lower() in keep else w[:1].upper() + w[1:])
    return " ".join(out)


def load(name: str):
    p = CAREER / name
    if not p.exists():
        return {}
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def build() -> str:
    facts = load("facts.yaml")
    projects = load("projects.yaml")
    contact = (load("contact.yaml") or {}).get("identity", {})

    ident = facts.get("identity", {})
    name = ident.get("name") or contact.get("name") or "Your Name"
    title = ident.get("headline") or "Your Headline"
    location = contact.get("location") or ident.get("location") or ""
    email = contact.get("email") or ident.get("email")
    phone = (contact.get("phone") or "").strip()
    linkedin = (ident.get("linkedin") or "").replace("https://www.", "").replace("https://", "").rstrip("/")
    github = (ident.get("github") or "").replace("https://", "").rstrip("/")

    contact_parts = [location]
    if email:
        contact_parts.append(email)
    if phone:
        contact_parts.append(phone)
    if linkedin:
        contact_parts.append(linkedin)
    if github:
        contact_parts.append(github)

    md: list[str] = []
    md.append(f"# {name}")
    md.append("")
    md.append(f"**{title}**")
    md.append("")
    md.append(" | ".join(contact_parts))
    md.append("")

    summary = one_line(facts.get("summary", {}).get("long") or facts.get("summary", {}).get("short") or "")
    if summary:
        md += ["## Summary", "", summary, ""]

    skills = facts.get("skills", {})
    if skills:
        md += ["## Key Skills", ""]
        for key, items in skills.items():
            label = SKILL_LABELS.get(key, key.replace("_", " ").title())
            if items:
                md.append(f"**{label}:** " + ", ".join(items))
                md.append("")

    experience = facts.get("experience") or []
    if experience:
        md += ["## Professional Experience", ""]
        for exp in experience:
            company = exp.get("company", "")
            role = exp.get("title", "")
            loc = exp.get("location", "")
            dates = fmt_range(exp.get("start", ""), exp.get("end", ""))
            head = " | ".join(x for x in [company, loc] if x)
            md.append(f"### {head}")
            md.append(f"**{role}** | {dates}")
            md.append("")
            for b in exp.get("bullets") or []:
                md.append(f"- {one_line(b)}")
            md.append("")

    order_key = lambda p: int(p.get("cv_order") or 999)
    featured_github = sorted(
        [p for p in (projects.get("projects") or []) if p.get("featured") and not p.get("forked")],
        key=order_key,
    )
    github_featured_names = {p.get("name") for p in featured_github}
    featured_resume = sorted(
        [
            p
            for p in (facts.get("resume_projects") or [])
            if p.get("featured") and p.get("on_github") not in github_featured_names
        ],
        key=order_key,
    )

    if featured_github or featured_resume:
        md += ["## Projects", ""]
        for p in featured_github:
            title_p = p.get("title") or pretty_repo(p.get("name", ""))
            stack = p.get("stack") or p.get("topics") or ([p["language"]] if p.get("language") else [])
            md.append(f"### {title_p}")
            joined = " / ".join(stack)
            tag = "[" + joined + "]" if stack else ""
            link = "GitHub: " + p["url"] if p.get("url") else ""
            line = " - ".join(x for x in [tag, link] if x)
            if line:
                md.append("*" + line + "*")
            md.append("")
            items = p.get("bullets") or split_sentences(p.get("summary") or "")
            for b in items:
                md.append(f"- {one_line(b)}")
            md.append("")
        for p in featured_resume:
            md.append(f"### {p.get('name', '')}")
            stack = p.get("stack") or []
            if stack:
                md.append("*[" + " / ".join(stack) + "]*")
                md.append("")
            items = p.get("bullets") or split_sentences(p.get("summary") or "")
            for b in items:
                md.append(f"- {one_line(b)}")
            md.append("")

    education = facts.get("education") or []
    if education:
        md += ["## Education", ""]
        for e in education:
            md.append(
                f"**{e.get('degree', '')}** - {e.get('institution', '')} | {fmt_range(e.get('start', ''), e.get('end', ''))}"
            )
        md.append("")

    render_cfg = facts.get("render") or facts.get("rules") or {}
    show_certs = render_cfg.get("cv_certifications", True)
    certs = [c for c in (facts.get("certifications") or []) if c.get("featured")] if show_certs else []
    if certs:
        md += ["## Certifications", ""]
        for c in certs:
            md.append(f"- {c.get('name', '')} - {c.get('issuer', '')} ({c.get('year', '')})")
        md.append("")

    langs = facts.get("languages") or []
    if langs:
        md += [f"**Languages:** {', '.join(langs)}", ""]

    return "\n".join(md).rstrip() + "\n"


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    text = build()
    OUT.write_text(text, encoding="utf-8")
    words = len(text.split())
    print(f"Wrote {OUT} ({words} words, {text.count(chr(10))} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
