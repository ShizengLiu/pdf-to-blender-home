# Usage

## Runtime

Use Python 3.11 or newer, the packages in `assets/requirements.txt`, and Blender. The agent must be able to inspect page images and run commands. Run all examples from the skill root, using your virtual environment's Python.

```sh
python scripts/workflow.py doctor
python scripts/workflow.py doctor --blender "/custom/path/to/blender"
```

`doctor` reports dependency versions and Blender discovery. It does not render or prove that your GPU backend works. Discovery checks the explicit argument, or `BLENDER`, `PATH`, and common macOS/Windows installation locations. An invalid explicit path is an error, not a request to silently choose another binary.

## From a new PDF

```sh
python scripts/workflow.py init "/path/to/floor plan.pdf" --project "work/my-home"
```

The directory must not already exist. Input is copied to `input/plan.pdf`; source hash, page metadata, PNGs, text and vector objects are retained. The new `scene.json` remains pending.

The agent now inspects the pages, calibrates dimensions, creates scene geometry using the [scene format](../references/scene-format.md), and runs:

```sh
python scripts/workflow.py overlay --project "work/my-home"
```

Overlay colors: green slabs, red walls, blue segment openings, purple furniture footprints. This supports visual review; it does not automatically establish geometric accuracy.

After the agent checks the overlays and resolves critical unknowns, it records actual review notes and sets the status to `ready`:

```sh
python scripts/workflow.py validate --project "work/my-home"
python scripts/workflow.py build --project "work/my-home" --quality preview
# Inspect the PNGs, correct scene.json, then:
python scripts/workflow.py build --project "work/my-home" --quality final
```

GPU failures can be diagnosed with `--device cpu`. A custom executable can be supplied with `--blender`. These options belong to `build` (and `--blender` also to `doctor`). Always quote paths containing spaces.

## Deliveries

Each build creates a fresh `builds/001`, `002`, etc. `latest.json` points to the latest successful build. Failed build directories and their logs remain for diagnosis.

| Output | Purpose |
|---|---|
| `model.blend` | All geometry, first floor visible by default |
| `floor-<id>.blend` | Corresponding floor and camera ready to view |
| `renders/` | Two overviews per floor plus interior cameras |
| `scene.json`, `source.json`, `input-plan.pdf` | Inputs and provenance |
| `reproduce/` | Builder scripts used for this specific delivery |
| `VIEWING.md`, `audit.json`, `build.log` | Assumptions, checks and diagnostics |
| `manifest.json`, `delivery.zip` | Checksums and verified archive |

Toggle floor and Roof collections in Blender's Outliner. Use the main file when viewing the complete staircase: isolated upper-floor files hide lower stair pieces for clarity.

## Troubleshooting

- **PDF changed:** start a new project. Do not manually replace hashes to reuse old geometry without reviewing the new drawing.
- **Missing calibration:** obtain one real dimension and identify its endpoints in PDF coordinates.
- **Empty vectors:** the page may be a scan. Visually trace it; image presence is not wall geometry.
- **Review pending:** inspect overlays and add meaningful review notes. The flag is not a substitute for review.
- **Blender not found:** pass its executable, not the `.app` directory on macOS. On Windows, use the full `blender.exe` path if discovery fails.
- **Already running:** let the current build finish. OS locks release when their process exits; deleting the lock file is unnecessary.
- **Rendering fails:** inspect the numbered build log. Try CPU if GPU initialization fails; do not mark a failed render as complete.
- **A tool cannot load the skill:** verify it received the entire folder, the agent can inspect images, and local command execution is available. Host-specific metadata alone cannot supply those capabilities.

When moving a project to another machine, keep relative input/reference folders together. Assumptions and review notes may be written in the user's language; file I/O is explicitly UTF-8.
