"""SBAT worker. Run via sbat.py using Blender's embedded Python."""

import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sbat_core import (MIN_BLENDER, PROFILES, VERSION, capped, new_file,
                       rgba8_mib, write_json)


def select_scene(name):
    scene = bpy.data.scenes.get(name) if name else bpy.context.scene
    if scene is None:
        raise ValueError(f"Scene not found: {name!r}")
    return scene


def check_input(path):
    if bpy.app.version < MIN_BLENDER:
        raise RuntimeError(f"Requires Blender {'.'.join(map(str, MIN_BLENDER))} or newer")
    if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != Path(path).resolve():
        raise RuntimeError("Blender did not load the requested input file")


def image_info(image):
    width, height = (int(value) for value in image.size)
    source = image.source
    packed = bool(image.packed_file) or bool(getattr(image, "packed_files", ()))
    status = "not-checked"
    if packed:
        status = "packed"
    elif source in {"GENERATED", "VIEWER"}:
        status = "internal"
    elif source == "FILE":
        if not image.filepath:
            status = "no-path"
        else:
            resolved = bpy.path.abspath(image.filepath, library=image.library)
            status = "exists" if Path(resolved).is_file() else "missing"
    # UDIMs, sequences and movies require per-tile/per-frame checks, not supported here.
    return {
        "name": image.name, "source": source, "width": width, "height": height,
        "rgba8_single_image_mib": rgba8_mib(width, height), "file_status": status,
    }


def audit_scene(scene):
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    stats = []
    unique_meshes = {}
    for obj in meshes:
        mesh = obj.data
        # The key distinguishes linked data blocks that can have matching names.
        unique_meshes[mesh.as_pointer()] = mesh
        stats.append({
            "name": obj.name, "vertices": len(mesh.vertices),
            "polygons": len(mesh.polygons), "modifier_count": len(obj.modifiers),
        })
    stats.sort(key=lambda item: (-item["polygons"], item["name"]))
    images = [image_info(image) for image in bpy.data.images
              if image.source != "VIEWER"]
    images.sort(key=lambda item: (-item["rgba8_single_image_mib"], item["name"]))
    missing = [image["name"] for image in images if image["file_status"] in {"missing", "no-path"}]
    large = [image["name"] for image in images
             if max(image["width"], image["height"]) > 2048]
    warnings = []
    if missing:
        warnings.append("Some ordinary external image files are missing or have no path.")
    if large:
        warnings.append("Review images larger than 2048 pixels; avoid downscaling detail blindly.")
    if any(item["polygons"] > 500000 for item in stats):
        warnings.append("At least one base mesh exceeds 500,000 polygons; inspect modifiers and instancing.")
    if not scene.camera:
        warnings.append("Selected scene has no active camera.")
    return {
        "schema_version": 1, "tool_version": VERSION,
        "blender_version": bpy.app.version_string, "scene": scene.name,
        "render": {
            "engine": scene.render.engine,
            "resolution_x": scene.render.resolution_x,
            "resolution_y": scene.render.resolution_y,
            "resolution_percentage": scene.render.resolution_percentage,
        },
        "geometry": {
            "scene_objects": len(scene.objects), "mesh_objects": len(meshes),
            "unique_mesh_data_blocks": len(unique_meshes),
            "base_polygons_per_object_total": sum(item["polygons"] for item in stats),
            "base_polygons_unique_total": sum(len(mesh.polygons) for mesh in unique_meshes.values()),
            "top_mesh_objects": stats[:20],
        },
        "images": {
            "scope": "all loaded file image data blocks except viewer images",
            "image_count": len(images),
            "rgba8_single_image_mib_sum": round(sum(item["rgba8_single_image_mib"] for item in images), 3),
            "items": images, "large_image_names": large, "missing_image_names": missing,
        },
        "warnings": warnings,
        "limitations": [
            "Base meshes only: evaluated modifiers, Geometry Nodes, particles and instances are not expanded.",
            "RGBA8 estimate is not VRAM usage: excludes float formats, mipmaps, render buffers, UDIM tiles and overhead.",
            "Only ordinary FILE images are checked for missing external files.",
            "Warnings use configurable-in-code heuristics, not hardware detection or benchmarks.",
        ],
    }


def plan_settings(scene, profile_name, simplify=False, cpu=False, denoise=None):
    """Plan a list of concrete (property owner, field, before, after) settings."""
    changes = []
    notes = []

    def propose(owner, label, name, value):
        if not hasattr(owner, name):
            notes.append(f"Unavailable setting: {label}.{name}")
            return
        old = getattr(owner, name)
        if old != value:
            changes.append((owner, label, name, old, value))

    def cap(owner, label, name, maximum):
        if hasattr(owner, name):
            propose(owner, label, name, capped(getattr(owner, name), maximum))
        else:
            notes.append(f"Unavailable setting: {label}.{name}")

    if profile_name:
        profile = PROFILES[profile_name]
        cap(scene.render, "render", "resolution_percentage", profile.resolution_percent)
        if profile.persistent_data is False:
            propose(scene.render, "render", "use_persistent_data", False)
        if scene.render.engine == "CYCLES":
            cap(scene.cycles, "cycles", "samples", profile.cycles_samples)
        elif scene.render.engine.startswith("BLENDER_EEVEE") and hasattr(scene, "eevee"):
            cap(scene.eevee, "eevee", "taa_render_samples", profile.eevee_samples)
        else:
            notes.append("Render engine has no engine-specific sample preset; resolution cap still applies.")
        if simplify:
            propose(scene.render, "render", "use_simplify", True)
            cap(scene.render, "render", "simplify_subdivision", profile.subdivision)
            cap(scene.render, "render", "simplify_subdivision_render", profile.subdivision)
            notes.append("Simplify can change subdivision and other globally simplified features; compare renders.")
    if denoise is not None:
        if scene.render.engine != "CYCLES":
            raise ValueError("--denoise/--no-denoise is only available for a Cycles scene")
        propose(scene.cycles, "cycles", "use_denoising", denoise)
    if cpu:
        if scene.render.engine != "CYCLES":
            raise ValueError("--cpu is only available for a Cycles scene")
        propose(scene.cycles, "cycles", "device", "CPU")
    return changes, notes


def describe_changes(changes):
    return [{"property": f"{label}.{name}", "before": old, "after": new}
            for _, label, name, old, new in changes]


def apply_changes(changes):
    for owner, label, name, _, new in changes:
        setattr(owner, name, new)
        if getattr(owner, name) != new:
            raise RuntimeError(f"Blender did not apply {label}.{name}: {new!r}")


def optimize(scene, args):
    report_path = new_file(args["report"], ".json")
    before = audit_scene(scene)
    changes, notes = plan_settings(scene, args["profile"], args["simplify"], args["cpu"], args["denoise"])
    report = {
        "schema_version": 1, "tool_version": VERSION,
        "mode": "dry-run" if args["dry_run"] else "optimize",
        "profile": args["profile"], "scene": scene.name,
        "changes": describe_changes(changes), "notes": notes,
        "audit_before": before,
    }
    if not args["dry_run"]:
        output = new_file(args["output"], ".blend")
        if scene.library:
            raise ValueError("Cannot optimize a linked read-only scene; make it local first")
        apply_changes(changes)
        report["audit_after"] = audit_scene(scene)
        result = bpy.ops.wm.save_as_mainfile(
            filepath=str(output), copy=True, relative_remap=True, check_existing=False,
        )
        if "FINISHED" not in result or not output.is_file():
            raise RuntimeError("Blender did not save the requested copy")
        report["output_filename"] = output.name
    write_json(report_path, report)
    print(f"SBAT: report written to {report_path}")


def has_file_output(tree, seen=None):
    """Check compositor groups recursively, including shared/cyclic references."""
    if tree is None:
        return False
    if seen is None:
        seen = set()
    key = tree.as_pointer()
    if key in seen:
        return False
    seen.add(key)
    return any(node.type == "OUTPUT_FILE" or
               has_file_output(getattr(node, "node_tree", None), seen)
               for node in tree.nodes)


def render_frame(scene, args):
    output = new_file(args["output"], ".png")
    if not scene.camera:
        raise ValueError("Selected scene has no active camera")
    if scene.library:
        raise ValueError("Cannot change settings on a linked read-only scene")
    changes, _ = plan_settings(scene, args["profile"], args["simplify"], args["cpu"], args["denoise"])
    apply_changes(changes)
    scene.frame_set(args["frame"])
    # Avoid compositor File Output nodes potentially writing extra files.
    # Fail closed: users need to render such scenes manually.
    trees = (
        getattr(scene, "node_tree", None),
        getattr(scene, "compositing_node_group", None),
    )
    if any(has_file_output(tree) for tree in trees):
        raise ValueError("Compositor File Output nodes are not supported by render-frame")
    if scene.render.use_multiview:
        raise ValueError("Multiview rendering is not supported by render-frame")
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output)
    scene.render.use_file_extension = True
    result = bpy.ops.render.render(write_still=True, scene=scene.name)
    if "FINISHED" not in result or not output.is_file():
        raise RuntimeError("Blender did not produce the requested PNG")
    print(f"SBAT: rendered frame {args['frame']} to {output}")


def main():
    if "--" not in sys.argv or len(sys.argv[sys.argv.index("--") + 1:]) != 1:
        raise ValueError("Run this worker via sbat.py")
    args = json.loads(sys.argv[sys.argv.index("--") + 1])
    check_input(args["blend"])
    scene = select_scene(args["scene"])
    if args["command"] == "audit":
        write_json(args["report"], audit_scene(scene))
        print(f"SBAT: audit written to {args['report']}")
    elif args["command"] == "optimize":
        optimize(scene, args)
    elif args["command"] == "render-frame":
        render_frame(scene, args)
    else:
        raise ValueError("Unknown worker command")


if __name__ == "__main__":
    main()
