"""Render and reopen a known component in a new private output directory."""
import json
import math
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    require(len(args) == 1, "expected -- NEW_OUTPUT_DIRECTORY")
    out = Path(args[0]).absolute()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)

    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)

    def cube(name, location, dimensions):
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        obj = bpy.context.object
        obj.name, obj.dimensions = name, dimensions
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return obj

    cube("floor", (0, 0, -.1), (8, 8, .2))
    support = cube("machine", (0, 0, .75), (1.2, .8, 1.5))
    arm = cube("movable_arm", (0, 0, 1.5), (.8, .16, .16))
    arm.rotation_euler.z = math.radians(30)
    bpy.context.view_layer.update()
    min_z = min((support.matrix_world @ Vector(v)).z for v in support.bound_box)
    require(abs(min_z) < 1e-6, "machine lost contact with floor")
    require(abs(support.dimensions.z - 1.5) < 1e-6, "machine height must be 1.5 m")

    bpy.ops.object.camera_add(location=(4, -6, 3.8))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, .6)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.render.resolution_x, scene.render.resolution_y = 240, 180
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_stamp = False

    def render(name):
        path = out / name
        require(not path.exists() and not path.is_symlink(), f"output exists: {path}")
        scene.render.filepath = str(path)
        require('FINISHED' in bpy.ops.render.render(write_still=True), f"render cancelled: {name}")
        data = path.read_bytes()
        require(data.startswith(b'\x89PNG\r\n\x1a\n'), f"invalid PNG: {name}")
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            require(tuple(image.size) == (240, 180) and image.channels == 4, "unexpected rendered image")
            pixels = image.pixels[:]
            require(len(pixels) == 240 * 180 * 4 and all(math.isfinite(x) for x in pixels),
                    "invalid rendered pixels")
            return data, pixels
        finally:
            bpy.data.images.remove(image)

    _, before_rgb = render("baseline.png")
    arm.rotation_euler.z = math.radians(65)
    bpy.context.view_layer.update()
    _, after_rgb = render("candidate.png")
    changed_pixels = sum(before_rgb[i:i+3] != after_rgb[i:i+3] for i in range(0, len(before_rgb), 4))
    require(changed_pixels > 0, "identical RGB pixels after edit")
    fixture = out / "fixture.blend"
    require(not fixture.exists() and not fixture.is_symlink(), "fixture exists")
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(fixture)), "save cancelled")
    opened = bpy.ops.wm.open_mainfile(filepath=str(fixture), use_scripts=False, load_ui=False)
    require('FINISHED' in opened, "fixture could not be reopened")
    angle = bpy.data.objects['movable_arm'].rotation_euler.z
    require(abs(angle - math.radians(65)) < 1e-6, "arm pose changed on reload")
    print("PROBE_JSON " + json.dumps(dict(contact=True, scale=True, saved_reopened=True,
          changed_pixels=changed_pixels, camera="matched", engine="Workbench", resolution=[240, 180])), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Blender may otherwise log Python exceptions and still exit zero.
        raise SystemExit(f"FAIL asset_probe: {exc}") from exc
