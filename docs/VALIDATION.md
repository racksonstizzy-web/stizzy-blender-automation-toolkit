# Validation status — SBAT 0.1.0

Validation performed on 2026-12-21 with Python 3.12.16 and Blender 4.3.2 on Linux. Tests used a locally generated synthetic scene (cube, shared mesh object, camera, light and test images), not a production scene or third-party assets.

## Results

| Check | Result |
| --- | --- |
| Python source compilation | Pass |
| Pure Python unit tests | 10/10 pass |
| Base mesh audit, shared data, oversized/missing image checks | Pass |
| Report overwrite and missing scene handling | Pass |
| Profile dry-run; resolution cap; low Cycles sample count preserved | Pass |
| New blend copy reopens; relative external asset resolves; source checksum unchanged | Pass |
| Eevee sample cap and opt-in simplify plan; incompatible CPU request rejected | Pass |
| Tiny Cycles CPU PNG render and existing-output protection | Pass |

A first Cycles render attempt revealed that the local Blender build lacks OpenImageDenoise support. The toolkit now preserves the source's denoising setting unless the user explicitly selects `--denoise` or `--no-denoise`; the final integration fixture disables denoising and the CPU render passed. Denoising performance and availability were not tested.

## Compatibility matrix

| Environment | Status |
| --- | --- |
| Blender 4.3.2, Linux | Integration suite passed on the synthetic fixture |
| Blender 4.2 LTS | Intended minimum; not tested |
| Blender 5.x, including 5.1.x | Intended target; not tested |
| Windows/PowerShell | Instructions provided; not tested |
| Eevee final frame rendering | Not tested |
| Cycles GPU rendering and GTX 1050 Ti / 4 GB VRAM | Not tested |
| Complex production scenes, imported rigs, UDIMs and simulations | Not tested |

These are functionality checks, not render-speed or memory benchmarks. No claim is made that the tool reduces render time or achieves a specific VRAM target on any hardware.

## Reproduce locally

From the repository root:

```bash
python --version
blender --version
python -m py_compile sbat.py sbat_core.py blender_worker.py tests/test_core.py tests/create_fixture.py tests/integration.py
python -m unittest discover -s tests -v
python tests/integration.py --blender blender
```

If needed, supply the absolute path to the Blender executable. Test artifacts are placed in a temporary directory and removed after each run. Use `--skip-render` to skip the PNG check; clearly disclose that in any reported results.
