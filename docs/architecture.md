# Architecture

This document explains the design behind the `career-knowledge-base` skill. It describes responsibilities and data flow only. It contains no real personal data.

## Core idea

Separate the source of truth from the presentation layer.

- The knowledge base stores career facts once, in structured and narrative files.
- Sync and render tools transform those files into project lists and generated resume artifacts.
- The skill teaches an agent how to route updates, preserve curated fields, validate edits, and regenerate outputs.

Because generated artifacts are rebuilt from source files, a fact changed in one place flows to every output. Hand-editing a generated file is treated as a defect, because the next regeneration would silently discard the change.

## Layers

```text
Private inputs (yours only)
  career/contact.yaml ........ private contact details, gitignored
  raw source resumes ......... kept outside the KB or redacted first

Truth layer (curated by hand, with agent help)
  career/facts.yaml .......... identity, skills, experience, private projects,
                               education, certifications
  career/master.md ........... long-form narrative and talking points

Project layer (synced, then curated)
  career/projects.yaml ....... public repositories plus curated title, summary,
                               category, featured flag, and order
  master.md GitHub index ..... regenerated block inside the narrative file

Generation layer (never hand-edited)
  output/ .................... CV and resume artifacts rendered from the KB

Agent layer
  SKILL.md ................... routing rules, workflows, validation, privacy
                               defaults for an OpenCode agent
```

## Data flow: GitHub sync

1. A sync tool reads the public repositories of the configured GitHub username.
2. Repository fields land in `career/projects.yaml`, and the GitHub index block in `career/master.md` is regenerated.
3. Curated fields are preserved across syncs: human title, stack notes, approved summary, category, featured flag, and display order.
4. A new repository stays unfeatured until the user reviews its README with the agent and approves it for generated outputs.

Preserving curated fields is the key design decision. Automation handles discovery and bookkeeping. Humans keep editorial control over what represents them.

## Data flow: edit and regenerate

1. The user reports a change in plain language, for example a new role, a private project, a skill, or a certification.
2. The agent routes the change to the owning file in the truth layer.
3. Edited YAML is parsed to catch syntax errors before anything else runs.
4. Project render tools regenerate outputs from the KB.
5. The agent reports the change by file and field, so the user can audit exactly what moved.

## Trust boundaries

- **Public template (this repository):** skill instructions, blank templates with placeholders, and a fictional example. Safe to publish.
- **Private knowledge base (your project):** filled-in facts, narrative, project curation, and contact details. Keep it in a private repository or a local folder.
- **Generated outputs:** shareable artifacts derived from the private KB. Review them before publishing, because they reflect your real details.

The included `.gitignore` enforces the boundary inside a working folder: private contact data, raw source material, generated outputs, and local environments stay out of git. The fictional example KB under `career/` is tracked on purpose so the tools run out of the box; move real data to a private repository before filling it in.

## Design choices worth copying

- **One owner per fact.** Every file owns a slice of the truth, and the skill contains a routing table so updates land in the right place.
- **Automation with a confirmation gate.** Syncs and drafts are automatic. Featuring, skills additions, and confidential details need user approval.
- **Regenerate, do not patch.** Outputs are rebuilt from source, which keeps formats consistent as the KB evolves.
- **Validate before reporting.** Syntax checks and regeneration run before the agent claims a change is done.
