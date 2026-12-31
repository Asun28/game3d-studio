import bpy, math, json, pathlib, sys
from mathutils import Vector
out=pathlib.Path(sys.argv[sys.argv.index('--')+1]); out=out.resolve(); out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
def cube(name,location,dimensions):
    bpy.ops.mesh.primitive_cube_add(size=1,location=location)
    ob=bpy.context.object; ob.name=name; ob.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return ob
base=cube('floor',(0,0,-.1),(8,8,.2))
support=cube('machine',(0,0,.75),(1.2,.8,1.5))
arm=cube('movable_arm',(0,0,1.5),(.8,.16,.16))
arm.rotation_euler.z=math.radians(30)
bpy.context.view_layer.update()
def minz(ob): return min((ob.matrix_world @ Vector(v)).z for v in ob.bound_box)
assert abs(minz(support))<1e-6
assert abs(support.dimensions.z-1.5)<1e-6
# Camera matches candidate and baseline.
bpy.ops.object.camera_add(location=(4,-6,3.8))
cam=bpy.context.object; cam.rotation_euler=(Vector((0,0,.6))-cam.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene; scene.camera=cam; scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'; scene.display.shading.color_type='MATERIAL'
scene.render.resolution_x=240;scene.render.resolution_y=180;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(out/'baseline.png');bpy.ops.render.render(write_still=True)
arm.rotation_euler.z=math.radians(65); bpy.context.view_layer.update()
scene.render.filepath=str(out/'candidate.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'fixture.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'fixture.blend'),use_scripts=False)
assert abs(bpy.data.objects['movable_arm'].rotation_euler.z-math.radians(65))<1e-6
print('PROBE_JSON '+json.dumps({'contact':True,'scale':True,'saved_reopened':True,'camera':'matched','engine':'Workbench','resolution':[240,180]}))
