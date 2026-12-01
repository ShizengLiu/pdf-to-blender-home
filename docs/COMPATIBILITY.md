# Compatibility

Status date: 2026-12-01. Format compatibility, script portability, Blender execution and agent decision quality are different claims.

## Agent hosts

| Host | Package integration | End-to-end status |
|---|---|---|
| Codex desktop on macOS | `SKILL.md` plus optional `agents/openai.yaml` | Original workflow executed in this environment; English package checked and exercised with local scripts |
| Claude Code | Standard `SKILL.md` folder under `.claude/skills` | Installation guidance based on official docs; no Claude Code runtime available for an agent session test |
| Cursor | Standard skill folder under `.cursor/skills` | Installation guidance based on official docs; no Cursor agent runtime available for an agent session test |
| Other Agent Skills hosts | Shared name/description metadata, references and scripts | Must provide image inspection and local execution; not individually tested |

Changing the agent may change interpretation and review quality. A passing script suite does not prove that another model will correctly read a new drawing.

## Operating systems and renderers

| Scope | Status |
|---|---|
| macOS 26.5.2 ARM64, Python 3.12.14 | 18 local tests passed, including PDF intake, overlays and cross-process locking |
| Blender 5.2.1, Apple Metal | English release built a two-storey model and rendered all five preview views |
| GitHub-hosted Ubuntu, macOS and Windows; Python 3.11 and 3.12 | All six CI jobs passed, with 18 tests in each job; Blender was not installed on these runners |
| Blender versions other than 5.2.1 | Not verified; APIs may differ, particularly shader inputs and modifiers |
| CPU rendering | One 320 x 240 / 4-sample render passed on the same Mac; not a performance benchmark |

Windows uses `msvcrt` byte-range locking; Unix systems use `fcntl.flock`. File I/O is UTF-8. Status output escapes characters that legacy consoles cannot encode, while JSON still decodes to the original path. Commands use argument arrays rather than shell interpolation. These adaptations are exercised by the same portable tests on each runner.

Hosted evidence: [successful six-job workflow](https://github.com/ShizengLiu/pdf-to-blender-home/actions/runs/46600375561), code commit `3cc67f17e977906e54587e8799361e4edde0c9f5`, 2026-12-01. The first run exposed a Windows console-encoding failure with Chinese paths; the fix and a dedicated regression test are included in this passing run.

## Release validation

Local validation on 2026-12-01:

- 18 unittest cases passed; installed dependency versions: pdfplumber 0.11.9, Pillow 13.0.0, pypdfium2 5.13.0.
- Skill metadata validation passed. All shipped agent instructions, messages and documentation are English; the tests intentionally contain a Unicode filename.
- Blender 5.2.1 generated 230 objects, 8 wall segments, 6 openings and 10 item groups across two floors; no external textures or non-finite mesh coordinates.
- Three `.blend` files, five 1100 x 900 PNGs and a hash/CRC-verified archive were produced. The upper-floor file was reopened and its collection visibility and camera checked.
- Metal rendered the full preview set; a separate CPU smoke render succeeded. This release did not run an external Claude Code or Cursor agent session.
- Hosted CI passed on Ubuntu, macOS and Windows with both tested Python versions. This verifies scripts and package metadata, not Blender rendering on Windows/Linux or another agent's interpretation of a drawing.

No unavailable agent or operating system is labeled passed by inference. A CPU smoke render does not establish full-resolution CPU performance.

## Official format references

- [Agent Skills specification](https://agentskills.io/specification)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Cursor skills](https://prod.cursor.com/help/customization/skills)

Paths and host discovery behavior can change; consult the host's documentation if a copied skill is not discovered.
