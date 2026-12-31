import bpy, json, pathlib, sys, math, hashlib
p=pathlib.Path(sys.argv[sys.argv.index('--')+1]); out=pathlib.Path(sys.argv[sys.argv.index('--')+2])
assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='2b1009685f128381e1dfe316381a781b8a76df96e9d1fe94c00f296b6c4223bb'
assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=str(p.resolve()),use_scripts=False,load_ui=False)
s=bpy.context.scene
meshes=[o for o in s.objects if o.type=='MESH']
libs=[str(l.filepath) for l in bpy.data.libraries]
texts=[t.name for t in bpy.data.texts]
external_images=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
print('SCENE '+json.dumps({'version':bpy.app.version_string,'objects':len(s.objects),'meshes':len(meshes),'vertices':sum(len(o.data.vertices) for o in meshes),'cameras':sum(o.type=='CAMERA' for o in s.objects),'text_blocks':texts,'libraries':libs,'external_images':external_images,'camera':s.camera.name if s.camera else None}),flush=True)
assert meshes and all(math.isfinite(v) for o in meshes for v in o.location)
assert not libs and not external_images, 'dependent external data not opened or rendered'
assert s.camera is not None
# Disable original node/material/render output execution; only mesh shape and camera are tested using Workbench.
s.render.engine='BLENDER_WORKBENCH'; s.render.resolution_x=320; s.render.resolution_y=180; s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'; s.render.filepath=str(out.resolve())
bpy.ops.render.render(write_still=True)
print('RENDER_OK',out.stat().st_size,flush=True)
wing=bpy.data.objects['crane__Wing_near_raised_fold']; before=wing.location.copy(); wing.location.x+=0.5; bpy.context.view_layer.update(); assert abs(wing.location.x-before.x-.5)<1e-5
changed=out.with_name(out.stem+'-edited.png'); assert not changed.exists(); s.render.filepath=str(changed.resolve()); bpy.ops.render.render(write_still=True); print('EDIT_OK',changed.stat().st_size,flush=True)
