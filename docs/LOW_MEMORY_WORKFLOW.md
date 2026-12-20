# A practical low-memory Blender workflow

This is guidance for artists with modest GPUs (including 4 GB cards), not a hardware benchmark or guaranteed memory budget.

## 1. Audit before touching anything

Keep a clean master scene and run `audit` on a representative shot. Inspect:

- `base_polygons_per_object_total` versus `base_polygons_unique_total`: repeated objects can share mesh data, so these numbers answer different questions.
- `top_mesh_objects`: examine expensive meshes and their modifiers individually.
- `large_image_names`: images over 2048 pixels are flagged for review, not automatically resized.
- `missing_image_names`: repair broken ordinary external file paths in Blender before rendering.
- `warnings` and `limitations`: base geometry and RGBA8 estimates cannot predict real render memory.

For example, one 4096 × 4096 RGBA8 image contains roughly 64 MiB of uncompressed pixel data. A scene may still use much more memory due to other data and processing.

## 2. Establish an artist-approved baseline

Render a still frame from the master scene in Blender. Note the engine, resolution, sample settings, wall-clock time, approximate peak system/GPU memory from your system monitor, and visual details important to the shot.

Try the `preview` or `low-vram` profile in dry-run first. Review each proposed change. Save a separate copy only after reviewing the plan.

## 3. Compare one variable at a time

| Symptom | First experiment | Inspect afterward |
| --- | --- | --- |
| Slow previews | Lower the resolution percentage and sample ceiling | Silhouette, edges, shadows, noise |
| Memory pressure | Test a lower-resolution preview, inspect high-resolution textures | Texture detail and memory monitor |
| Dense meshes | Inspect top base meshes and evaluated modifiers; consider instances | Deformation and silhouette |
| GPU allocation errors in Cycles | Test a CPU render of the same copy | Time, RAM, output integrity |
| Missing assets | Fix links or relative paths before rendering | Reopen and verify on the target machine |

Do not blindly simplify character rigs, facial meshes, or shared environment assets. The optional simplify switch may also interact with pre-existing global simplification settings. Preserve source files, compare images, and document the chosen settings.

## 4. Use a reusable production layout

```text
MyFilm/
  assets/
    characters/
    environments/
    props/
    materials/
    textures/
  scenes/       master and derived .blend files
  shots/        shot-specific planning
  renders/      PNG frame outputs
  reports/      JSON audits and profile change reports
  cache/        disposable generated data
  references/   licensed or self-created references
```

Separate asset creation from shot files. Name files predictably and keep the original version before any optimization. Commit scripts and documentation rather than private or large production assets unless you intend to share them.

## 5. Record reproducible validation

For every meaningful benchmark, record Blender version, operating system, CPU/GPU, VRAM and RAM, render engine, scene complexity, profile, resolution, sample count, render time, and memory observations. Avoid comparing different cameras, lighting, assets or frames without documenting changes.

## Technical references

- [Blender command-line options](https://docs.blender.org/manual/en/5.1/advanced/command_line/arguments.html)
- [Blender Python API: RenderSettings](https://docs.blender.org/api/current/bpy.types.RenderSettings.html)
- [Blender Python API: save_as_mainfile](https://docs.blender.org/api/current/bpy.ops.wm.html#bpy.ops.wm.save_as_mainfile)
- [Blender Python API](https://docs.blender.org/api/current/)

The links describe Blender's own interfaces; they are not evidence of SBAT compatibility on every Blender version.
