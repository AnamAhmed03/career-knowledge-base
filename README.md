# career-knowledge-base: single-source-of-truth career knowledge base and ATS CV generator

Most people keep many versions of their resume, plus GitHub projects, plus a LinkedIn profile, and the facts slowly drift apart: different job titles, different start dates, old emails, outdated details, and projects that never make it onto the CV. This project fixes that for one person at a time.

It stores your career facts **once** in plain YAML and Markdown, and generates an ATS-friendly CV in Markdown and styled DOCX from that single source. GitHub repos are synced into the project list by script, and an agent skill describes how to keep everything updated.

## What is in the box

- `career/facts.yaml` - structured truth with fictional example content: identity, summary, skills, experience, projects, education, certifications, and functional render settings
- `career/projects.yaml` - GitHub repos (synced), with curated title, stack, bullets, `featured`, `cv_order`, `category`
- `career/master.md` - long-form narrative, project talking points, interview STAR stories, auto GitHub index
- `career/contact.yaml` - private contact details for your own copy (gitignored; start from the example)
- `career/contact.yaml.example` - blank contact template with placeholders
- `tools/redact.py` - removes sensitive identifiers such as phone numbers from resume files; moves originals to `archive/`
- `tools/sync_github.py` - pulls public GitHub repos into `career/projects.yaml`, refreshes the master index
- `tools/render_cv.py` - renders `output/cv.md`
- `tools/render_cv_docx.py` - renders `output/cv.docx` (Arial, blue headings, clickable links)
- `SKILL.md` - OpenCode agent skill with maintenance workflows
- `templates/` - blank starting forms for the KB files
- `WALKTHROUGH.md` - step-by-step usage guide and return checklist
- `docs/architecture.md` - how the truth layer, sync layer, and generated outputs fit together

## Quick start

Requires Python 3.10+ and the packages in `requirements.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

1. Copy `career/contact.yaml.example` to `career/contact.yaml` and fill it in.
2. Replace the fictional example content in `career/facts.yaml` (and `career/master.md`, `career/projects.yaml`) with your own, or start blank from `templates/`.
3. Set your GitHub username and sync repos:
   ```powershell
   $env:GITHUB_USER = "your-github-username"
   .\.venv\Scripts\python.exe tools\sync_github.py
   ```
4. Curate the repos you want on the CV in `career/projects.yaml`: set `featured: true`, `summary_manual: true`, a clean `summary`, `stack`, `bullets`, `category`, and `cv_order` (1 = first).
5. Render:
   ```powershell
   .\.venv\Scripts\python.exe tools\render_cv.py
   .\.venv\Scripts\python.exe tools\render_cv_docx.py
   ```
6. Optional: drop old resumes into the project root and run `tools/redact.py` to build a redacted corpus.

## Install the skill

Copy this folder into your project as `.opencode/skills/career-knowledge-base/`, or into your global OpenCode skills directory at `~/.config/opencode/skills/career-knowledge-base/`. Restart OpenCode after installing, because skills are loaded at startup and are not hot-reloaded.

Example prompts that trigger the skill:

- `sync github`
- `I pushed a new repo, please review it`
- `I built X at work, add it to my knowledge base`
- `I learned a new skill, add it`
- `I got a new certification, add it`
- `render cv`

## How the CV is built

- `render_cv.py` and `render_cv_docx.py` read `facts.yaml`, `projects.yaml`, and `contact.yaml` only.
- Projects shown on the CV are the entries with `featured: true`: GitHub repos sorted by `cv_order`, then flagged `resume_projects` that are not already covered by a featured GitHub repo.
- Sections: header, summary, key skills, professional experience, projects, certifications (gated by the `render.cv_certifications` setting in `facts.yaml`), education, languages.
- Outputs are generated files. Never hand-edit them, edit the KB and re-render.

## Customise privately

The template ships with functional render settings only (output formats, page target, certifications toggle) under `render:` in `career/facts.yaml`. Add your own project conventions in your private copy of the KB, and keep private contact details in `career/contact.yaml` only. Nothing about one user project conventions needs to live in this public template.

## Privacy and publishing notes

The files under `career/` in this repository contain fictional placeholder content, tracked on purpose so the tools run out of the box. Before using this for real data, move your filled-in knowledge base to a private repository or a local folder.

Keep these private and out of git: your `archive/`, `without_phone_number_resumes/`, `career/contact.yaml`, `career/resumes.md`, `REDACTION_REPORT.md`, and real outputs. The included `.gitignore` covers them.

Never commit filled-in private contact details or raw source resumes to a public repository.

## Requirements

See `requirements.txt`: `pyyaml`, `python-docx`, `pymupdf`, `pypdf`.

## License

MIT. See [LICENSE](LICENSE).
