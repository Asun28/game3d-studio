"""Inspect the digest-pinned origami scene in Blender with auto-execution disabled."""
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile

DIGEST = "2b1009685f128381e1dfe316381a781b8a76df96e9d1fe94c00f296b6c4223bb"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_and_render(source, work):
    import bpy

    opened = bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False, load_ui=False)
    require('FINISHED' in opened, "Blender could not open the verified scene")
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == 'MESH']
    libs = [str(lib.filepath) for lib in bpy.data.libraries]
    texts = [text.name for text in bpy.data.texts]
    external = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    require(meshes and all(math.isfinite(v) for obj in meshes for v in obj.location),
            "missing mesh or nonfinite mesh position")
    require(not libs and not external and not texts, "unexpected external dependencies or scripts")
    require(scene.camera is not None, "camera missing")
    print("SCENE " + json.dumps(dict(
        version=bpy.app.version_string, objects=len(scene.objects), meshes=len(meshes),
        vertices=sum(len(obj.data.vertices) for obj in meshes),
        cameras=sum(obj.type == 'CAMERA' for obj in scene.objects),
        text_blocks=texts, libraries=libs, external_images=external, camera=scene.camera.name,
    )), flush=True)
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.resolution_x, scene.render.resolution_y = 320, 180
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_stamp = False

    def render(name):
        path = work / name
        scene.render.filepath = str(path)
        require('FINISHED' in bpy.ops.render.render(write_still=True), f"render cancelled: {name}")
        data = path.read_bytes()
        require(data.startswith(b'\x89PNG\r\n\x1a\n'), f"invalid PNG: {name}")
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            require(tuple(image.size) == (320, 180) and image.channels == 4, "unexpected rendered image")
            pixels = image.pixels[:]
            require(len(pixels) == 320 * 180 * 4 and all(math.isfinite(x) for x in pixels),
                    "invalid rendered pixels")
            return data, pixels
        finally:
            bpy.data.images.remove(image)

    original, before_rgb = render("original.png")
    wing = bpy.data.objects["crane__Wing_near_raised_fold"]
    before = wing.location.x
    wing.location.x += .5
    bpy.context.view_layer.update()
    require(abs(wing.location.x - before - .5) < 1e-5, "wing did not move by 0.5 m")
    edited, after_rgb = render("edited.png")
    changed_pixels = sum(before_rgb[i:i+3] != after_rgb[i:i+3] for i in range(0, len(before_rgb), 4))
    require(changed_pixels > 0, "identical RGB pixels after edit")
    return original, edited, changed_pixels


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    require(len(args) == 2, "expected -- INPUT.blend NEW_OUTPUT.png")
    source, out = (Path(p).absolute() for p in args)
    require(out.suffix.lower() == ".png", "expected a .png output")
    changed = out.with_name(out.stem + "-edited.png")
    for dest in (out, changed):
        require(not dest.exists() and not dest.is_symlink(), f"output exists: {dest}")
    require(source.is_file(), "missing local scene file")
    with source.open("rb") as stream:
        data = stream.read(29_229_187 + 1)
    require(hashlib.sha256(data).hexdigest() == DIGEST, "scene SHA-256 mismatch")
    # Open only the verified bytes, even if the original path is replaced.
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        verified = work / "scene.blend"
        verified.write_bytes(data)
        original, edited, changed_pixels = inspect_and_render(verified, work)
        with out.open("xb") as first, changed.open("xb") as second:
            first.write(original)
            second.write(edited)
    print("RENDER_OK", len(original), flush=True)
    print("EDIT_OK", len(edited), "CHANGED_PIXELS", changed_pixels, flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"FAIL scene_probe: {exc}") from exc
