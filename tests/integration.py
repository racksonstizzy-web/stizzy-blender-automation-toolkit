"""End-to-end tests with a real local Blender executable; no downloads."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(argv, expected=True):
    process = subprocess.run(argv, text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=180)
    if (process.returncode == 0) != expected:
        raise AssertionError(f"Unexpected exit {process.returncode}: {argv}\n{process.stdout}")
    return process.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--skip-render", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="sbat-test-") as temp:
        root = Path(temp)
        scene = root / "fixture.blend"
        command([args.blender, "--background", "--factory-startup", "--disable-autoexec",
                 "--python-exit-code", "1", "--python", str(ROOT / "tests/create_fixture.py"),
                 "--", str(scene)])
        original = digest(scene)
        cli = [sys.executable, str(ROOT / "sbat.py"), "--blender", args.blender]
        audit = root / "audit.json"
        command(cli + ["audit", str(scene), "--report", str(audit)])
        data = json.loads(audit.read_text())
        assert data["scene"] == "SBAT Fixture", data
        assert data["geometry"]["mesh_objects"] == 2, data
        assert data["geometry"]["unique_mesh_data_blocks"] == 1, data
        assert "Wide test image" in data["images"]["large_image_names"], data
        assert "Missing test image" in data["images"]["missing_image_names"], data
        assert digest(scene) == original
        print("PASS: real Blender audit (mesh data, oversized/missing images, source unchanged)")

        primary_report = digest(audit)
        command(cli + ["audit", str(scene), "--report", str(audit)], expected=False)
        assert digest(audit) == primary_report
        command(cli + ["audit", str(scene), "--scene", "Does not exist",
                       "--report", str(root / "bad.json")], expected=False)
        assert not (root / "bad.json").exists()
        print("PASS: report overwrite and missing scene rejected")

        plan = root / "plan.json"
        command(cli + ["optimize", str(scene), "--profile", "low-vram", "--dry-run",
                       "--report", str(plan)])
        changes = json.loads(plan.read_text())["changes"]
        assert any(c["property"] == "render.resolution_percentage" and c["after"] == 60
                   for c in changes), changes
        assert not any(c["property"] == "cycles.samples" for c in changes), changes
        assert digest(scene) == original
        print("PASS: dry run caps resolution without raising already low Cycles samples")

        target = root / "output dir"
        target.mkdir()
        copy = target / "optimized.blend"
        command(cli + ["optimize", str(scene), "--profile", "low-vram", "--output",
                       str(copy), "--report", str(root / "optimized.json")])
        assert copy.is_file()
        assert digest(scene) == original
        report = root / "readback.json"
        command(cli + ["audit", str(copy), "--report", str(report)])
        readback = json.loads(report.read_text())
        assert readback["render"]["resolution_percentage"] == 60, readback
        asset = next(i for i in readback["images"]["items"] if i["name"] == "Relative external asset")
        assert asset["file_status"] == "exists", asset
        command(cli + ["optimize", str(scene), "--profile", "preview", "--output",
                       str(scene), "--report", str(root / "forbidden.json")], expected=False)
        assert digest(scene) == original
        print("PASS: optimized copy reopens, relative external asset resolves, source overwrite refused")

        eevee = root / "eevee.blend"
        command([args.blender, "--background", "--factory-startup", "--disable-autoexec",
                 "--python-exit-code", "1", "--python", str(ROOT / "tests/create_fixture.py"),
                 "--", str(eevee), "BLENDER_EEVEE_NEXT"])
        eevee_plan = root / "eevee-plan.json"
        command(cli + ["optimize", str(eevee), "--profile", "preview", "--dry-run",
                       "--simplify", "--report", str(eevee_plan)])
        eevee_changes = json.loads(eevee_plan.read_text())["changes"]
        assert any(c["property"] == "eevee.taa_render_samples" and c["after"] == 16
                   for c in eevee_changes), eevee_changes
        assert any(c["property"] == "render.use_simplify" and c["after"] is True
                   for c in eevee_changes), eevee_changes
        command(cli + ["optimize", str(eevee), "--profile", "preview", "--cpu",
                       "--dry-run", "--report", str(root / "eevee-bad.json")], expected=False)
        print("PASS: Eevee sample cap, opt-in simplify plan and unsupported CPU flag rejected")

        if not args.skip_render:
            png = root / "frame.png"
            command(cli + ["render-frame", str(copy), "--frame", "1", "--output", str(png), "--cpu"])
            assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            command(cli + ["render-frame", str(copy), "--frame", "1", "--output", str(png)], expected=False)
            print("PASS: real Cycles CPU PNG render and overwrite protection")
    print("All selected Blender integration checks passed.")


if __name__ == "__main__":
    main()
