#!/usr/bin/env python3
"""Render the master ATS-friendly CV as a styled Word document (.docx).

Reads:  career/facts.yaml, career/projects.yaml, career/contact.yaml
Writes: output/cv.docx
Run:    .venv\\Scripts\\python.exe tools\\render_cv_docx.py
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
CAREER = ROOT / "career"
OUT = ROOT / "output" / "cv.docx"

FONT = "Arial"
ACCENT = RGBColor(0x44, 0x68, 0xB1)
LINK = RGBColor(0x3B, 0x82, 0xF6)
BODY = RGBColor(0x33, 0x33, 0x33)
RULE = "666666"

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


def one_line(text: str) -> str:
    return " ".join((text or "").split())


def split_sentences(text: str) -> list[str]:
    text = one_line(text)
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [x for x in parts if x]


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


def style_run(run, size=9.0, bold=False, color=BODY, font=FONT, underline=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.underline = underline
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font)
    return run


def add_hyperlink(paragraph, url: str, text: str, size=9.5, bold=True, color=LINK, underline=True):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)
    rpr.append(rfonts)
    if bold:
        rpr.append(OxmlElement("w:b"))
    if underline:
        u = OxmlElement("w:u")
        u.set(qn("w:val"), "single")
        rpr.append(u)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), str(color))
    rpr.append(c)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size * 2))))
    rpr.append(sz)
    szcs = OxmlElement("w:szCs")
    szcs.set(qn("w:val"), str(int(round(size * 2))))
    rpr.append(szcs)
    new_run.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)
    return hyperlink


def add_bottom_border(paragraph, color=RULE, size=8):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    ppr.append(pbdr)


def tight(p, before=0.0, after=1.0, left=None, first=None):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    if left is not None:
        pf.left_indent = Inches(left)
    if first is not None:
        pf.first_line_indent = Inches(first)


def para(doc, text="", size=9.0, bold=False, color=BODY, before=0.0, after=1.0,
         left=None, first=None, align=None):
    p = doc.add_paragraph()
    tight(p, before, after, left, first)
    if align is not None:
        p.alignment = align
    if text:
        style_run(p.add_run(text), size=size, bold=bold, color=color)
    return p


def section(doc, title):
    p = para(doc, title, size=10.0, bold=True, color=ACCENT, before=4.5, after=2.0)
    add_bottom_border(p)
    return p


def right_tab(p, pos=7.66):
    p.paragraph_format.tab_stops.add_tab_stop(Inches(pos), WD_TAB_ALIGNMENT.RIGHT)
    return p


def bullet(doc, text):
    p = para(doc, "", left=0.16, first=-0.12, after=0.8)
    style_run(p.add_run("• " + one_line(text)), size=9.0, color=BODY)
    return p


def build():
    facts = load("facts.yaml")
    projects = load("projects.yaml")
    contact = (load("contact.yaml") or {}).get("identity", {})

    ident = facts.get("identity", {})
    name = ident.get("name") or contact.get("name") or "Your Name"
    title = ident.get("headline") or "Your Headline"
    location = contact.get("location") or ident.get("location") or ""
    email = contact.get("email") or ident.get("email") or ""
    phone = (contact.get("phone") or "").strip()
    linkedin = ident.get("linkedin") or ""
    github = ident.get("github") or ""
    linkedin_label = linkedin.replace("https://www.", "").replace("https://", "").rstrip("/")
    github_label = github.replace("https://", "").rstrip("/")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Inches(0.3)
    sec.right_margin = Inches(0.3)
    sec.top_margin = Inches(0.3)
    sec.bottom_margin = Inches(0.3)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(9)
    normal.font.color.rgb = BODY
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)

    # Header
    para(doc, name, size=16.0, bold=True, color=ACCENT, after=1.0)
    para(doc, title, size=10.0, bold=True, color=BODY, after=1.5)
    cp = para(doc, "", size=10.0, after=2.0)
    bits = [location, email]
    if phone:
        bits.append(phone)
    style_run(cp.add_run(" | ".join(b for b in bits if b)), size=10.0, color=BODY)
    if linkedin:
        style_run(cp.add_run(" | "), size=10.0, color=BODY)
        add_hyperlink(cp, linkedin, "LinkedIn", size=10.0, bold=False, underline=True)
    if github:
        style_run(cp.add_run(" | "), size=10.0, color=BODY)
        add_hyperlink(cp, github, "GitHub", size=10.0, bold=False, underline=True)

    # Summary
    summary = one_line(facts.get("summary", {}).get("long") or facts.get("summary", {}).get("short") or "")
    if summary:
        section(doc, "Summary")
        para(doc, summary, size=9.0, color=BODY, after=1.0)

    # Key Skills
    skills = facts.get("skills", {})
    if skills:
        section(doc, "Key Skills")
        for key, items in skills.items():
            if not items:
                continue
            label = SKILL_LABELS.get(key, key.replace("_", " ").title())
            p = para(doc, "", size=9.0, after=1.0)
            style_run(p.add_run(label + ": "), size=9.0, bold=True, color=BODY)
            style_run(p.add_run(", ".join(items)), size=9.0, color=BODY)

    # Professional Experience
    experience = facts.get("experience") or []
    if experience:
        section(doc, "Professional Experience")
        for exp in experience:
            company = exp.get("company", "")
            role = exp.get("title", "")
            loc = exp.get("location", "")
            dates = fmt_range(exp.get("start", ""), exp.get("end", ""))
            p = right_tab(para(doc, "", size=9.5, after=0.5))
            style_run(p.add_run(company), size=9.5, bold=True, color=BODY)
            if loc:
                style_run(p.add_run("\t" + loc), size=9.5, color=BODY)
            p = right_tab(para(doc, "", size=9.5, after=1.5))
            style_run(p.add_run(role), size=9.5, color=BODY)
            style_run(p.add_run("\t" + dates), size=9.5, color=BODY)
            for b in exp.get("bullets") or []:
                bullet(doc, b)

    # Projects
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
        section(doc, "Projects")
        for p in featured_github:
            title_p = p.get("title") or pretty_repo(p.get("name", ""))
            stack = p.get("stack") or p.get("topics") or ([p["language"]] if p.get("language") else [])
            tp = para(doc, "", size=9.5, after=0.5)
            style_run(tp.add_run(title_p), size=9.5, bold=True, color=BODY)
            if stack or p.get("url"):
                tp2 = para(doc, "", size=9.0, after=1.5)
                if stack:
                    style_run(tp2.add_run("[" + " / ".join(stack) + "]"), size=9.0, color=BODY)
                if p.get("url"):
                    if stack:
                        style_run(tp2.add_run(" | "), size=9.0, color=BODY)
                    add_hyperlink(tp2, p["url"], "Project Link", size=9.5, bold=True, underline=True)
            items = p.get("bullets") or split_sentences(p.get("summary") or "")
            for b in items:
                bullet(doc, b)
        for p in featured_resume:
            tp = para(doc, "", size=9.5, after=0.5)
            style_run(tp.add_run(p.get("name", "")), size=9.5, bold=True, color=BODY)
            stack = p.get("stack") or []
            if stack:
                tp2 = para(doc, "", size=9.0, after=1.5)
                style_run(tp2.add_run("[" + " / ".join(stack) + "]"), size=9.0, color=BODY)
            items = p.get("bullets") or split_sentences(p.get("summary") or "")
            for b in items:
                bullet(doc, b)

    # Certifications (hidden while render.cv_certifications is false)
    render_cfg = facts.get("render") or facts.get("rules") or {}
    show_certs = render_cfg.get("cv_certifications", True)
    certs = [c for c in (facts.get("certifications") or []) if c.get("featured")] if show_certs else []
    if certs:
        section(doc, "Certifications")
        for c in certs:
            para(doc, f"{c.get('name', '')} - {c.get('issuer', '')} ({c.get('year', '')})", size=9.0, after=1.0)

    # Education
    education = facts.get("education") or []
    if education:
        section(doc, "Education")
        for e in education:
            p = right_tab(para(doc, "", size=9.5, after=1.0))
            style_run(p.add_run(f"{e.get('degree', '')} - {e.get('institution', '')}"), size=9.5, bold=True, color=BODY)
            style_run(p.add_run("\t" + fmt_range(e.get('start', ''), e.get('end', ''))), size=9.5, color=BODY)

    langs = facts.get("languages") or []
    if langs:
        p = para(doc, "", size=9.0, before=2.0, after=1.0)
        style_run(p.add_run("Languages: "), size=9.0, bold=True, color=BODY)
        style_run(p.add_run(", ".join(langs)), size=9.0, color=BODY)

    return doc


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    doc = build()
    doc.save(OUT)
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
