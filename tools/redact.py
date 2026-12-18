#!/usr/bin/env python3
"""Redact sensitive identifiers such as phone numbers from resume files.

Moves new resume files from the project root into archive/, writes redacted
copies to without_phone_number_resumes/, and rebuilds career/resumes.md plus
REDACTION_REPORT.md.
Run with the project venv:  .venv\\Scripts\\python.exe tools\\redact.py
"""
from __future__ import annotations

import re
import shutil
from datetime import date
from pathlib import Path

import pymupdf
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive"
REDACTED = ROOT / "without_phone_number_resumes"
CAREER = ROOT / "career"
REPORT = ROOT / "REDACTION_REPORT.md"
EXTS = {".pdf", ".docx", ".txt"}

# Example pattern for one locale: a 10 digit mobile number with an optional
# country or area prefix. Adapt this pattern to your region before use.
PHONE_CANDIDATE = re.compile(
    r"(?<![\d+])(?:(?:\+?91|0)[ \t\-\.\)]{0,3})?[6-9](?:[ \t\-\.]{0,3}\d){9}(?!\d)"
)


def digits_only(s: str) -> str:
    return re.sub(r"\D", "", s)


def valid_phone(s: str) -> str | None:
    d = digits_only(s)
    if len(d) == 10 and d[0] in "6789":
        return d
    if len(d) == 11 and d[0] == "0" and d[1] in "6789":
        return d[1:]
    if len(d) == 12 and d.startswith("91") and d[2] in "6789":
        return d[2:]
    return None


def mask_phone(raw: str) -> str:
    core = valid_phone(raw) or digits_only(raw)
    if len(core) <= 4:
        return "*" * len(core)
    return core[:2] + "*" * (len(core) - 4) + core[-4:]


def find_matches(text: str):
    out = []
    for m in PHONE_CANDIDATE.finditer(text):
        if valid_phone(m.group(0)):
            out.append((m.start(), m.end(), m.group(0)))
    return out


PASSPORT_LABELLED = re.compile(
    r"(?i)\b(?:passport(?:\s*(?:no|number|num|#)\.?)?|pp\s*no\.?)\s*[:\-]?\s*"
    r"([A-PR-WY][1-9]\d{5}[1-9]|[A-Z]{2}\d{7})\b"
)
PASSPORT_STANDALONE = re.compile(r"\b[A-PR-WY][1-9]\d{5}[1-9]\b")
DOB_PATTERN = re.compile(
    r"(?i)\b(?:d\.?o\.?b\.?|date\s+of\s+birth|born(?:\s+on)?)\s*[:\-]?\s*"
    r"(\d{1,2}[\/\-.]\d{1,2}[\/\-.]\d{4}"
    r"|\d{4}[\/\-.]\d{1,2}[\/\-.]\d{1,2}"
    r"|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4})"
)


def find_all(text: str):
    """Return (start, end, kind, raw) for phone, passport, and DOB matches."""
    out = [(s, e, "phone", raw) for s, e, raw in find_matches(text)]
    labelled = []
    for m in PASSPORT_LABELLED.finditer(text):
        s, e = m.span(1)
        labelled.append((s, e, "passport", m.group(1)))
    for m in PASSPORT_STANDALONE.finditer(text):
        if not any(a <= m.start() and m.end() <= b for a, b, _, _ in labelled):
            labelled.append((m.start(), m.end(), "passport", m.group(0)))
    out.extend(labelled)
    for m in DOB_PATTERN.finditer(text):
        s, e = m.span(1)
        out.append((s, e, "dob", m.group(1)))
    out.sort(key=lambda x: x[0])
    return out


def mask_value(kind: str, raw: str) -> str:
    if kind == "phone":
        return "phone:" + mask_phone(raw)
    if kind == "passport":
        return "passport:" + raw[0] + "*" * max(len(raw) - 2, 0) + (raw[-1] if len(raw) > 1 else "")
    if kind == "dob":
        return "dob:" + re.sub(r"\d", "*", raw)
    return kind + ":***"


def strip_all(text: str) -> str:
    for s, e, _kind, _raw in reversed(find_all(text)):
        text = text[:s] + text[e:]
    return text


def redact_pdf(src: Path, dst: Path):
    doc = pymupdf.open(src)
    samples: list[str] = []
    for page in doc:
        raw = page.get_text("rawdict")
        annots = 0
        for block in raw.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                chars = [ch for span in line.get("spans", []) for ch in span.get("chars", [])]
                if not chars:
                    continue
                line_text = "".join(c["c"] for c in chars)
                for s, e, kind, m in find_all(line_text):
                    rects = [pymupdf.Rect(c["bbox"]) for c in chars[s:e]]
                    if not rects:
                        continue
                    r = rects[0]
                    for rr in rects[1:]:
                        r |= rr
                    x0, x1 = r.x0, r.x1
                    if x1 - x0 > 1.5:
                        x0 += 0.4
                        x1 -= 0.4
                    y0, y1 = r.y0, r.y1
                    if y1 - y0 > 1.5:
                        y0 += 0.2
                        y1 -= 0.2
                    page.add_redact_annot(pymupdf.Rect(x0, y0, x1, y1), fill=False)
                    annots += 1
                    samples.append(mask_value(kind, m))
        for link in page.get_links():
            if (link.get("uri") or "").lower().startswith("tel:"):
                try:
                    page.delete_link(link)
                except Exception:
                    pass
        if annots:
            try:
                page.apply_redactions(
                    images=pymupdf.PDF_REDACT_IMAGE_NONE,
                    graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                )
            except TypeError:
                page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)

    try:
        meta = doc.metadata or {}
        changed = False
        for k, v in list(meta.items()):
            if isinstance(v, str) and find_all(v):
                meta[k] = strip_all(v)
                changed = True
        if changed:
            doc.set_metadata(meta)
    except Exception:
        pass
    try:
        xmp = doc.get_xml_metadata()
        if xmp and find_all(xmp):
            doc.set_xml_metadata(strip_all(xmp))
    except Exception:
        pass

    doc.save(dst, garbage=3, deflate=True)

    residual = 0
    vdoc = pymupdf.open(dst)
    for page in vdoc:
        residual += len(find_all(page.get_text()))
    return len(samples), residual, samples


XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def _redact_ts(ts):
    text = "".join(t.text or "" for t in ts)
    matches = find_all(text)
    if not matches:
        return 0, []
    mask = [False] * len(text)
    for s, e, _kind, _raw in matches:
        for i in range(s, e):
            mask[i] = True
    pos = 0
    for t in ts:
        old = t.text or ""
        new = "".join(ch for i, ch in enumerate(old) if not mask[pos + i])
        pos += len(old)
        if new != old:
            t.text = new
            if new[:1].isspace() or new[-1:].isspace() or new == "":
                t.set(XML_SPACE, "preserve")
    return len(matches), [mask_value(kind, raw) for _, _, kind, raw in matches]


def _docx_roots(doc):
    roots = [doc.element.body]
    for sec in doc.sections:
        for hf in (
            sec.header,
            sec.footer,
            sec.first_page_header,
            sec.first_page_footer,
            sec.even_page_header,
            sec.even_page_footer,
        ):
            try:
                if not hf.is_linked_to_previous:
                    roots.append(hf._element)
            except Exception:
                pass
    return roots


def redact_docx(src: Path, dst: Path):
    doc = Document(str(src))
    total = 0
    samples: list[str] = []
    for root in _docx_roots(doc):
        for p in list(root.iter(qn("w:p"))):
            ts = [t for t in p.iter(qn("w:t")) if t.text]
            if not ts:
                continue
            n, s = _redact_ts(ts)
            total += n
            samples.extend(s)
    doc.save(str(dst))
    residual = count_matches_docx(dst)
    return total, residual, samples


def docx_text(path: Path) -> str:
    doc = Document(str(path))
    lines = []
    for p in doc.element.body.iter(qn("w:p")):
        lines.append("".join(t.text or "" for t in p.iter(qn("w:t"))))
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def count_matches_docx(path: Path) -> int:
    doc = Document(str(path))
    total = 0
    for root in _docx_roots(doc):
        for p in root.iter(qn("w:p")):
            txt = "".join(t.text or "" for t in p.iter(qn("w:t")))
            total += len(find_all(txt))
    return total


def redact_txt(src: Path, dst: Path):
    text = src.read_text(encoding="utf-8", errors="replace")
    matches = find_all(text)
    new = strip_all(text)
    dst.write_text(new, encoding="utf-8")
    return len(matches), len(find_all(new)), [mask_value(k, m) for _, _, k, m in matches]


REGION_SCRUB = [
    # Optional: strip or replace region-specific wording from the generated corpus.
    # Example: ("City Name", "Remote"),
]


def scrub_region(text: str) -> str:
    for old, new in REGION_SCRUB:
        text = text.replace(old, new)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"[ \t]+([,.;:])", r"\1", text)
    return text


def pdf_text(path: Path) -> str:
    doc = pymupdf.open(path)
    out = "\n".join(page.get_text() for page in doc)
    return out.strip()


def main() -> int:
    ARCHIVE.mkdir(exist_ok=True)
    REDACTED.mkdir(exist_ok=True)
    CAREER.mkdir(exist_ok=True)

    for p in ROOT.iterdir():
        if p.is_file() and p.suffix.lower() in EXTS and not (ARCHIVE / p.name).exists():
            shutil.move(str(p), str(ARCHIVE / p.name))

    files = sorted(
        (p for p in ARCHIVE.iterdir() if p.is_file() and p.suffix.lower() in EXTS),
        key=lambda p: p.name.lower(),
    )
    rows = []
    md_parts = [
        "# Resume corpus (redacted)",
        "",
        f"_Generated {date.today().isoformat()} from `archive/`. Phone numbers and other sensitive identifiers removed._",
    ]

    for f in files:
        arch = ARCHIVE / f.name
        if not arch.exists():
            shutil.move(str(f), str(arch))
        src = arch
        dst = REDACTED / f.name
        ext = f.suffix.lower()
        try:
            if ext == ".pdf":
                n, residual, samples = redact_pdf(src, dst)
                clean = pdf_text(dst)
            elif ext == ".docx":
                n, residual, samples = redact_docx(src, dst)
                clean = docx_text(dst)
            else:
                n, residual, samples = redact_txt(src, dst)
                clean = dst.read_text(encoding="utf-8", errors="replace").strip()
        except Exception as exc:  # noqa: BLE001
            rows.append((f.name, "ERROR", 0, 0, str(exc)[:200]))
            continue

        md_parts += ["", "---", "", f"## {f.name}", "", "~~~~text", scrub_region(clean), "~~~~"]
        rows.append((f.name, ext.lstrip(".").upper(), n, residual, ", ".join(samples[:5]) or "-"))
        print(f"{f.name}: {n} match(es), residual={residual}", flush=True)

    (CAREER / "resumes.md").write_text("\n".join(md_parts) + "\n", encoding="utf-8")

    lines = [
        "# Redaction report",
        "",
        f"Run: {date.today().isoformat()}  |  Files: {len(rows)}  |  Output: `career/resumes.md`",
        "",
        "| File | Type | Matches | Residual | Masked samples |",
        "|---|---|---:|---:|---|",
    ]
    for name, kind, n, residual, info in rows:
        lines.append(f"| `{name}` | {kind} | {n} | {residual} | {info} |")
    bad = [r for r in rows if r[1] == "ERROR" or r[3] != 0]
    lines += ["", "Status: " + ("ALL CLEAN (0 residual, 0 errors)" if not bad else f"CHECK NEEDED: {len(bad)} file(s)")]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {CAREER / 'resumes.md'} and {REPORT}")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
