# Career KB

A small, file-based career knowledge base and CV generator.

- **Truth lives in YAML and Markdown**, not in a CV file.
- **The CV is generated** from the truth in Markdown and styled DOCX.
- **GitHub is synced by script** into the project list, and you choose which repos appear on the CV.
- **Redaction is part of the pipeline** for old resume files.

Read `README.md` first for setup. This file is the day-to-day workflow and the "when I come back later" checklist.

---

## Folder map

| Path | What it is | Edit by hand? |
|---|---|---|
| `career/facts.yaml` | Structured truth: identity, summary, skills, experience, projects, education, certifications, render settings, open questions | Yes |
| `career/projects.yaml` | GitHub repos synced by `tools/sync_github.py`; curated fields survive sync | Yes, curated fields only |
| `career/master.md` | Narrative, project talking points, STAR stories, auto GitHub index | Yes (not the auto index block) |
| `career/contact.yaml` | Email, phone, location, handles. Gitignored | Yes |
| `career/resumes.md` | Redacted corpus of old resumes | No (generated) |
| `tools/redact.py` | Redacts new resume files in the root, moves originals to `archive/`, rebuilds the corpus and report | No |
| `tools/sync_github.py` | Syncs public GitHub repos into `projects.yaml` and the master index | No |
| `tools/render_cv.py` | Builds `output/cv.md` | No |
| `tools/render_cv_docx.py` | Builds `output/cv.docx` | No |
| `archive/` | Unredacted originals. Never read, never commit | Never |
| `without_phone_number_resumes/` | Redacted copies of old resumes | No |
| `output/` | Generated CV files. Never hand-edit | Never |
| `SKILL.md` | OpenCode agent skill with maintenance workflows | Only if changing process |

Always run Python from the project venv: `.venv\Scripts\python.exe`. Never install packages globally.

---

## How to make common changes

### Change a fact, bullet, skill, or summary

1. Edit `career/facts.yaml`, and `career/master.md` for narrative versions.
2. Regenerate both CVs:
   ```powershell
   .\.venv\Scripts\python.exe tools\render_cv.py
   .\.venv\Scripts\python.exe tools\render_cv_docx.py
   ```
3. Validate YAML after any YAML edit:
   ```powershell
   .\.venv\Scripts\python.exe -c "import yaml,pathlib; [yaml.safe_load(pathlib.Path(p).read_text(encoding='utf-8')) for p in ['career/facts.yaml','career/projects.yaml']]; print('ok')"
   ```

### Refresh GitHub repos

```powershell
$env:GITHUB_USER = "your-github-username"
.\.venv\Scripts\python.exe tools\sync_github.py
```

- New repos arrive with `featured: false`, empty category, and no curated bullets.
- Sync preserves these curated fields on matching repo names: `title`, `stack`, `summary_manual` + `summary`, `bullets`, `featured`, `cv_order`, `category`.
- To feature a repo: edit its entry in `projects.yaml` with title, stack, bullets, category, `summary_manual: true`, a clean summary, `featured: true`, and `cv_order`. Keep 3 to 5 featured projects.
- Re-render both CVs.

### Reorder CV projects

Set `cv_order` (1 = first) on the featured entries and re-render. The YAML list order does not matter for the CV.

### Add your phone

Fill `phone` in `career/contact.yaml`. Never put it anywhere else in the KB. Re-render and it appears in both outputs.

### Show certifications on the CV

1. In `career/facts.yaml` set `render.cv_certifications: true`.
2. Mark certs with `featured: true`.
3. Re-render.

### Add a resume file to the redacted corpus

Drop the file in the project root, then run:

```powershell
.\.venv\Scripts\python.exe tools\redact.py
```

The original moves to `archive/`, a redacted copy goes to `without_phone_number_resumes/`, and `career/resumes.md` plus `REDACTION_REPORT.md` are rebuilt. Only run this on files you own. Do not leave third-party reference resumes in the root when you run it.

### Add a new role or company project

- Role: add an entry under `experience` in `facts.yaml` (company, location, title, start, end, bullets) and a section in `master.md`.
- Company project: add to `resume_projects` in `facts.yaml` (name, stack, summary, bullets, type, featured) and to `master.md`.

### Export a CV for applications

Open `output/cv.docx` in Word, check the 2-page layout, then File > Save As > PDF. Keep `output/cv.md` regenerated as well.

---

## Customise privately

This template ships with functional render settings only, under `render:` in `career/facts.yaml`. Add your own project conventions in your private copy of the KB, and keep private contact details in `career/contact.yaml` only. Treat any folder your project marks as private or unredacted as never-read, and work from the curated KB files and redacted corpus instead.

---

## Command reference

| Command | Purpose |
|---|---|
| `.venv\Scripts\python.exe tools\sync_github.py` | Sync GitHub repos and refresh the master index |
| `.venv\Scripts\python.exe tools\render_cv.py` | Build `output/cv.md` |
| `.venv\Scripts\python.exe tools\render_cv_docx.py` | Build `output/cv.docx` |
| `.venv\Scripts\python.exe tools\redact.py` | Redact new resume files and rebuild the corpus |

---

## When you come back later (checklist)

1. Open `output/cv.md` and `output/cv.docx` and confirm they look right.
2. Fill `phone` in `career/contact.yaml` if still empty, then re-render.
3. Run `sync_github.py` to see new repos.
4. Feature and order new projects with `featured` and `cv_order`.
5. Review `open_questions` at the bottom of `career/facts.yaml`.
6. Restart your agent if you changed the skill file.
