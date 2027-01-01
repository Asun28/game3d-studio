"""Create a new synthetic diagnostic scene. Use only from a factory-startup process."""
import bpy
import math
import sys
from pathlib import Path

target = Path(sys.argv[sys.argv.index("--")+1]).resolve()
if not bpy.app.background or not bpy.app.factory_startup or bpy.data.filepath or target.exists() or target.suffix != ".blend":
    raise RuntimeError("Requires factory startup and an unused output .blend path")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Contact test"
scene.frame_start, scene.frame_end = 1, 12
scene.unit_settings.system = 'METRIC'
scene.render.fps = 24


def marker(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.empty_display_size = 0.02
    return obj


def move(obj, f, xyz):
    obj.location = xyz
    obj.keyframe_insert("location", frame=f)


marker("Remote").location = (10000000, 0, 0)
plate = marker("Pan")
hold = marker("Grip", plate)
slip = marker("GripSlip", plate)
foot = marker("Sole")
travel = marker("Controller")
fast = marker("TooFast")
fixed = marker("OffsetGrip", plate)
fixed.location = (0.11, 0, 0)
for f in range(1, 13):
    t = f-1
    move(plate, f, (t*0.05, t*0.025, 1+0.005*t))
    plate.rotation_euler.z = t*math.pi/14
    plate.keyframe_insert("rotation_euler", frame=f)
    move(hold, f, (0.1, 0, 0 if f < 11 else 0.09))
    move(slip, f, (0.1, 0.012 if f == 7 else 0, 0))
    move(foot, f, (-0.025*t, 0, 0))
    move(travel, f, (0.025*t, 0, 0))
    move(fast, f, (0.030*t, 0, 0))

bpy.ops.object.armature_add(location=(0,0,0))
rig = bpy.context.object
rig.name = "HandRig"
rig.parent = plate
bone = rig.pose.bones[0]
bone.name = "Thumb"
for f in range(1, 13):
    bone.location = (0.005 if f == 4 else 0, 0, 0)
    bone.keyframe_insert("location", frame=f)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(target))
