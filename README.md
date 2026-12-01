# PDF to Blender Home

An Agent Skill for **editable Blender interiors, per-floor viewing files and renders** from residential floor-plan PDFs.

The agent interprets the drawing and checks scale. Python extracts references, validates scene data, builds in Blender, renders and packages the result. This is not an unattended converter that accurately infers every wall from any PDF.

## Deliverables

- Complete `model.blend` and `floor-<id>.blend` files that open each level directly.
- Plan/axonometric views for every floor and specified interior views.
- Procedural warm contemporary materials and common furniture; no external textures.
- Source provenance, assumptions, logs, audit, file hashes and a verified ZIP.
- Numbered builds that preserve earlier results.

## Install the skill

Clone the **entire folder**, including scripts, assets and references.

| Agent | Personal installation directory | Invocation |
|---|---|---|
| Codex | `~/.codex/skills/pdf-to-blender-home` | `$pdf-to-blender-home` |
| Claude Code | `~/.claude/skills/pdf-to-blender-home` | `/pdf-to-blender-home` |
| Cursor | `~/.cursor/skills/pdf-to-blender-home` | Select from the Agent skill menu |

Example for Codex, using an unused destination:

```sh
git clone https://github.com/ShizengLiu/pdf-to-blender-home.git ~/.codex/skills/pdf-to-blender-home
```

Change the destination for another host. Reload its skill discovery if needed. `agents/openai.yaml` is optional Codex UI metadata; the shared procedure is in `SKILL.md`.

The host needs image understanding, filesystem access and permission to execute Python and Blender. A chat-only agent needs an execution backend. See [compatibility](docs/COMPATIBILITY.md): matching the skill format does not establish end-to-end host compatibility.

## Runtime setup

Install Blender separately, then run in this folder:

```sh
python -m venv .venv
# macOS / Linux
.venv/bin/python -m pip install -r assets/requirements.txt
.venv/bin/python scripts/workflow.py doctor
# Windows PowerShell
.venv\Scripts\python.exe -m pip install -r assets/requirements.txt
.venv\Scripts\python.exe scripts/workflow.py doctor
```

Set `BLENDER` or pass `--blender "/path/to/blender"` for custom installations. Use `--device cpu` to bypass GPU initialization.

## Use it

Attach your PDF and ask:

> Use pdf-to-blender-home to create an editable Blender interior from this plan. Use warm contemporary finishes, provide separate floor views and render the main rooms. Ask only for critical missing dimensions.

The agent handles JSON and script execution. If the plan lacks reliable scale, provide one known real dimension.

To test the mechanics without an AI service:

```sh
python -m pip install -r requirements-dev.txt
python tests/test_workflow.py --prepare-integration work/demo
python scripts/workflow.py build --project work/demo/project --quality preview
```

This generates a synthetic test plan, not a customer drawing, and does not evaluate semantic recognition of unseen plans.

## Documentation

- [Commands, outputs and troubleshooting](docs/USAGE.md)
- [Scene format](references/scene-format.md)
- [Compatibility and evidence](docs/COMPATIBILITY.md)
- [Tests and CI scope](docs/TESTING.md)
- [Agent procedure](SKILL.md)

The repository contains reusable code and synthetic fixtures only. Private residential plans and earlier customer models are not required.
