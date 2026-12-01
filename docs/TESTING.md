# Testing

Install `requirements-dev.txt`, then run:

```sh
python -m unittest discover -s tests -p "test_*.py" -v
```

The 18-test suite covers source changes, dimension calibration, review gating, overlapping openings, floor elevations, unsupported items, shared-floor references, executable discovery, cross-process native file locking, Unicode/spaced paths, legacy console encoding, vector PDF extraction, scanned-PDF routing, overlays, skill metadata and local documentation links.

## Blender integration

```sh
python tests/test_workflow.py --prepare-integration work/smoke
python scripts/workflow.py build --project work/smoke/project --quality preview
python scripts/workflow.py build --project work/smoke/project --quality final
```

This creates a synthetic 6 x 5 m, two-storey plan and reviewed scene. Check three `.blend` files, five PNGs, an audit and the delivery ZIP. Reopen `floor-f2.blend` to verify first-floor visibility is disabled, second-floor visibility is enabled and its camera is `f2-axon`.

Inspect images for furniture orientation, open stairwells and unobstructed cameras. Numeric tests cannot replace this inspection. The generated fixture tests model construction; it does not test AI recognition accuracy on an unseen PDF.

## Continuous integration

`compatibility.yml` runs Python tests on macOS, Ubuntu and Windows with Python 3.11 and 3.12. Each job also validates generated UTF-8 JSON, overlays and dependency installation through the test suite. It does not install Blender or launch paid agent sessions.

Only successful workflow runs are evidence of those runner combinations. A configured matrix is not a passed test. See [COMPATIBILITY.md](COMPATIBILITY.md) for measured and untested scopes.

No API keys, customer plans or proprietary models are needed for the tests. Generated files stay under temporary directories or ignored `work/`.
