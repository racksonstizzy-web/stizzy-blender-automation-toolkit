# Stizzy Blender Automation Toolkit (SBAT)

**A small, local-first command-line toolkit for auditing and preparing Blender projects on modest hardware.**

SBAT is built for independent creators who want repeatable production workflows without a paid API, an AI subscription, a cloud render service, or a complex dependency stack. It uses Blender's own Python API and Python's standard library.

**Version 0.1.0 — early preview.** The toolkit is not a GPU memory allocator, automatic geometry optimizer or full production pipeline. It makes conservative, inspectable settings changes and leaves optimization decisions in the artist's hands.

## What it can do

| Command | Purpose |
| --- | --- |
| `init` | Create a consistent, reusable asset/scene/shot/render directory structure. |
| `audit` | Report base mesh counts, shared mesh data, large images, ordinary missing external image files and render settings as JSON. |
| `profiles` | Inspect the three built-in profiles before using them. |
| `optimize` | Dry-run a settings profile or save a separate optimized `.blend` copy, with a JSON record of changes. |
| `render-frame` | Render one frame to a new PNG without saving changes to the source scene. |

No network requests, telemetry, paid services or third-party Python packages are needed by the toolkit.

## Requirements

- Python 3.10+ available on the command line.
- Blender 4.2+ is the intended API baseline; the initial integration suite was run on Blender 4.3.2 (Linux, CPU render). See [validation](docs/VALIDATION.md) for what has actually been checked.
- Enough local storage and memory to open the scene. The low-VRAM profile is a starting point, not a guarantee of fitting a given scene in 4 GB of VRAM.
- A supported Blender render engine. Cycles and Eevee have sample caps; other engines only get applicable common settings.

Download this repository or clone it using Git, then open a terminal in the folder containing `sbat.py`:

```bash
git clone https://github.com/racksonstizzy-web/stizzy-blender-automation-toolkit.git
cd stizzy-blender-automation-toolkit
python sbat.py --help
```

On Windows use PowerShell. If Blender is not on PATH, pass its actual executable path **before** the command:

```powershell
py -3 sbat.py --blender "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" --help
```

The example installation path may differ on your computer. Replace it with the path to your actual Blender executable; Blender 5.1 is still an unverified target for SBAT.

## Quick start

Create a project with an organized directory tree:

```bash
python sbat.py init MyFilm
```

Open Blender, save an existing or new scene to `MyFilm/scenes/shot01.blend`, and then run:

```bash
python sbat.py audit MyFilm/scenes/shot01.blend --report MyFilm/reports/audit.json

python sbat.py optimize MyFilm/scenes/shot01.blend --profile low-vram --dry-run --report MyFilm/reports/plan.json

python sbat.py optimize MyFilm/scenes/shot01.blend --profile low-vram --output MyFilm/scenes/shot01_preview.blend --report MyFilm/reports/changes.json

python sbat.py render-frame MyFilm/scenes/shot01_preview.blend --frame 1 --output MyFilm/renders/frame0001.png
```

If you are using Cycles and GPU memory is insufficient, you can explicitly select CPU rendering with `--cpu` on `optimize` or `render-frame`. This may be substantially slower. It does not configure GPU devices.

For multi-scene files, use `--scene "Name of scene"` to select the scene. Otherwise, SBAT operates on the active scene.

## Render profiles

These are **ceilings**, not mandatory targets. A lower existing resolution percentage or sample count is preserved. The render engine is never switched by a profile.

| Profile | Resolution ceiling | Cycles sample ceiling | Eevee render sample ceiling | Opt-in subdivision ceiling |
| --- | ---: | ---: | ---: | ---: |
| preview | 50% | 16 | 16 | 1 |
| low-vram | 60% | 32 | 32 | 1 |
| balanced | 75% | 64 | 64 | 2 |

Cycles denoising is preserved by default. Use `--denoise` or `--no-denoise` to change it explicitly (enabling denoising requires a Blender build with a supported denoiser). Preview and low-vram profiles turn off persistent render data to reduce retained memory at the possible cost of longer subsequent renders. `--simplify` is optional and may visibly alter meshes and other globally simplified features. Compare against the original before adopting any profile.

A lower render resolution reduces pixel count but cannot eliminate texture, geometry, acceleration-structure or compositor memory requirements. The 'low-vram' name describes an intent, not a measured hardware result.

## Safety and scope

- Existing output files are rejected; output directories must already exist. Use `init` to create project folders.
- Optimization saves a new Blender file. Dry-run only writes a report; rendering does not save the scene.
- The worker disables Blender's automatic script execution and runs in background mode. This is not a security sandbox: use trusted `.blend` files.
- Ordinary relative external asset paths are remapped by Blender while saving copies. Check linked assets, caches and relative paths when moving between machines.
- Audit counts are based on original meshes, not evaluated modifiers, Geometry Nodes, particles or generated instances.
- Image memory figures are single-image RGBA8 estimates, **not measured VRAM**; float textures, UDIMs, mipmaps, render buffers and overhead are not measured.
- Rendering refuses multiview scenes and known compositor File Output nodes. Complex/custom render engines, external dependencies and arbitrary Blender scene behavior require manual validation.
- Reports may contain scene, object and asset names; review them before sharing publicly.
- Run one SBAT process per output path. The existence checks do not constitute a cross-process file lock.

For detailed workflow guidance, see [low-memory workflow](docs/LOW_MEMORY_WORKFLOW.md).

## Development and testing

```bash
python -m unittest discover -s tests -v
python tests/integration.py --blender blender
```

The integration test creates an original disposable scene in a temporary directory, tests report creation, dry-run, copy/reopen, relative asset resolution, and a tiny CPU render. No proprietary models or scenes are included. Add `--skip-render` if testing a machine that cannot render in background.

See [CONTRIBUTING.md](CONTRIBUTING.md) to submit reproducible bugs or small improvements, and [CHANGELOG.md](CHANGELOG.md) for version history.

## License

MIT for the original SBAT source and documentation. See [LICENSE](LICENSE). Blender and any third-party tools, assets or models remain subject to their own licenses; this repository does not distribute them.
