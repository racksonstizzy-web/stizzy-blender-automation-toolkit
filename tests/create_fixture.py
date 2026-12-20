"""Generate an original test scene; run only inside Blender."""
import bpy
from pathlib import Path
import sys

params = sys.argv[sys.argv.index("--") + 1:]
target = Path(params[0])
scene = bpy.context.scene
scene.name = "SBAT Fixture"
scene.render.engine = params[1] if len(params) > 1 else "CYCLES"
if scene.render.engine.startswith("BLENDER_EEVEE"):
    scene.eevee.taa_render_samples = 64
scene.cycles.device = "CPU"
scene.cycles.samples = 2
scene.cycles.use_denoising = False
scene.render.resolution_x = 64
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
# A duplicate linked mesh tests the difference between unique data and object totals.
cube = bpy.data.objects["Cube"]
duplicate = cube.copy()
duplicate.data = cube.data
duplicate.location.x = 2.5
scene.collection.objects.link(duplicate)
image = bpy.data.images.new("Wide test image", width=4096, height=8)
image.use_fake_user = True
missing = bpy.data.images.new("Missing test image", width=4, height=4)
missing.source = "FILE"
missing.filepath = "//not-present.png"
missing.use_fake_user = True
# Persist a real external image with a relative path to test Save As remapping.
external_path = target.parent / "asset.png"
asset = bpy.data.images.new("Asset source", width=4, height=4)
asset.filepath_raw = str(external_path)
asset.file_format = "PNG"
asset.save()
loaded = bpy.data.images.load(str(external_path), check_existing=False)
loaded.name = "Relative external asset"
loaded.filepath = "//asset.png"
loaded.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=str(target), relative_remap=False)
