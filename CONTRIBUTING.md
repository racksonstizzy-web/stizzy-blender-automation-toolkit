# Contributing to SBAT

Small, reproducible improvements are welcome. This project prioritizes practical value and accurate documentation over adding features for their own sake.

## Report a bug

Include the SBAT version, Blender version, operating system, exact command, error output, expected behavior, and whether the issue reproduces in a clean Blender file. If sharing a sample scene, ensure that you own or can redistribute its contents. Do not share confidential project names, credentials or customer data.

## Submit changes

1. Fork the repository and create a topic branch.
2. Keep the change scoped. Prefer the standard library and Blender's own API.
3. Add a unit test for pure Python behavior or an integration check for Blender features.
4. Run `python -m unittest discover -s tests -v`.
5. If Blender behavior changes, run `python tests/integration.py --blender <executable>` and state which Blender version was tested.
6. Explain compatibility, limitations and any visual or performance tradeoffs in the pull request.

Keep artist data safe: no in-place source overwrites, automatic decimation, hidden network calls, unnecessary dependency downloads or unconsented telemetry.

Only submit code and other materials you are entitled to contribute under this project's MIT license. Document relevant licenses for any proposed third-party dependency.

## Near-term roadmap (not implemented)

- Validate Blender 5.1.x and Windows on modest hardware.
- Add a repeatable, redistributable benchmark scene with measured results.
- Improve UDIM/linked asset audit coverage and optional evaluated geometry analysis.
- Explore shot manifests and resumable PNG sequence rendering.
- Consider a Blender sidebar UI after the core CLI and compatibility are stable.
