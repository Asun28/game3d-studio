"""Read-only Blender contact diagnostic. Run in a fresh background process."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def digest(path):
    with open(path, "rb") as handle:
        sha = hashlib.sha256()
        for block in iter(lambda: handle.read(1048576), b""):
            sha.update(block)
    return sha.hexdigest()


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def point(x):
    require(isinstance(x, list) and len(x) == 3 and all(map(number, x)), "Expected three finite coordinates")
    return Vector(x)


def transform(ref, deps):
    require(isinstance(ref, dict) and set(ref) in ({"object"}, {"object", "bone"}), "Invalid transform selector")
    require(all(isinstance(s, str) and s.strip() for s in ref.values()), "Missing object or bone name")
    matches = [obj for obj in bpy.context.view_layer.objects if obj.name == ref["object"]]
    require(len(matches) == 1, "Missing or ambiguous object in active view layer: " + ref["object"])
    src = matches[0]
    obj = src.evaluated_get(deps)
    mat = obj.matrix_world.copy()
    if "bone" in ref:
        pose = obj.pose
        bone = pose.bones.get(ref["bone"]) if pose else None
        require(bone is not None, "Missing pose bone: " + ref["bone"])
        mat = mat @ bone.matrix
    require(all(math.isfinite(c) for row in mat for c in row), "Nonfinite transform")
    require(abs(mat.to_3x3().determinant()) > 1e-12, "Degenerate transform")
    return mat


def inspect(scene, spec):
    require(isinstance(spec, dict), "Invalid interval")
    required = {"name", "frames", "marker", "limit_mm"}
    allowed = required | {"support", "offset", "expected", "travel"}
    require(required <= spec.keys() <= allowed, "Missing or unknown contact fields")
    name = spec["name"]
    require(isinstance(name, str) and name.strip() and name == name.strip(), "Invalid interval name")
    require(type(spec["frames"]) is list and len(spec["frames"]) == 2, "Invalid frame list")
    start, end = spec["frames"]
    require(type(start) is int and type(end) is int and
            scene.frame_start <= start < end <= scene.frame_end, "Need two or more in-range frames")
    limit = spec["limit_mm"]
    require(number(limit) and limit > 0, "Expected a positive limit_mm")
    require(spec["marker"] != spec.get("support"), "Marker cannot be its own support")
    if "travel" in spec:
        require(spec["travel"] not in (spec["marker"], spec.get("support")), "Travel must be independent")
    offset = point(spec.get("offset", [0, 0, 0]))
    anchor = point(spec["expected"]) if "expected" in spec else None
    mm = scene.unit_settings.scale_length * 1000.0
    errors = []
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        deps = bpy.context.evaluated_depsgraph_get()
        pos = transform(spec["marker"], deps) @ offset
        if "travel" in spec:
            # Supply this only for an in-place clip, as an additional world transform.
            pos = transform(spec["travel"], deps) @ pos
        support = transform(spec["support"], deps) if "support" in spec else None
        require(not bpy.app.autoexec_fail, "Blender blocked a script or driver. Use trusted baked motion.")
        if anchor is None:
            anchor = support.inverted() @ pos if support is not None else pos.copy()
        target = support @ anchor if support is not None else anchor
        magnitude = max(abs(c) for v in (pos, target) for c in v)
        require(magnitude * (2 ** -23) * mm < limit,
                "World coordinates too large for this tolerance. Rebase near the origin.")
        distance = (pos - target).length * mm
        require(math.isfinite(distance), "Nonfinite separation")
        errors.append(distance)
    i = max(range(len(errors)), key=errors.__getitem__)
    return dict(name=name, frames=[start, end], samples=len(errors), limit_mm=limit,
                basis="target alignment" if "expected" in spec else "drift only, first frame assumed correct",
                worst_frame=start+i, peak_mm=errors[i],
                first_over_frame=next((start+j for j, v in enumerate(errors) if v > limit), None),
                neighbourhood=[dict(frame=start+j, mm=errors[j]) for j in range(max(0,i-1), min(i+2,len(errors)))],
                status="FAIL" if errors[i] > limit else "PASS")


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "Duplicate JSON key")
    return obj


def check(plan):
    scene = bpy.context.scene
    source = bpy.data.filepath
    require(source and Path(source).is_file(), "Open a saved scene")
    require(not bpy.app.autoexec_fail, "Blender blocked a script or driver. Use trusted baked motion.")
    source_sha = digest(source)
    require(scene.unit_settings.system == "METRIC", "Set and confirm metric scene units on a working copy")
    require(plan.keys() == {"scene", "contacts"} and plan["scene"] == scene.name, "Wrong scene or plan keys")
    require(isinstance(plan["contacts"], list) and plan["contacts"], "No contacts")
    names = set()
    results = []
    original = scene.frame_current, scene.frame_subframe
    try:
        for spec in plan["contacts"]:
            try:
                row = inspect(scene, spec)
                require(row["name"] not in names, "Duplicate interval name")
                names.add(row["name"])
            except Exception as err:
                row = dict(status="BLOCKED", interval_number=len(results)+1, reason=str(err))
            results.append(row)
    finally:
        scene.frame_set(original[0], subframe=original[1])
    require(digest(source) == source_sha, "Source changed during measurement")
    states = {r["status"] for r in results}
    status = "BLOCKED" if "BLOCKED" in states else "FAIL" if "FAIL" in states else "PASS"
    return dict(status=status, contains_failure="FAIL" in states, scene=scene.name,
                blender=bpy.app.version_string, fps=scene.render.fps/scene.render.fps_base,
                metres_per_unit=scene.unit_settings.scale_length, source_sha256=source_sha,
                contacts=results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    try:
        data = args.plan.read_bytes()
        report = check(json.loads(data, object_pairs_hook=unique))
        report["plan_sha256"] = hashlib.sha256(data).hexdigest()
        report["checker_sha256"] = digest(__file__)
    except Exception as problem:
        report = dict(status="BLOCKED", reason=str(problem))
    with args.report.open("x", encoding="utf-8") as dest:
        json.dump(report, dest, indent=2, allow_nan=False)
        dest.write("\n")
    print("CONTACT CHECK", report["status"])
    if report["status"] != "PASS":
        raise RuntimeError("Read the JSON report for failures or missing evidence")


if __name__ == "__main__":
    main()
