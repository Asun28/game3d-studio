#!/usr/bin/env python3
"""Game3D Studio 1.1 | offline preflight, glTF audit and Cycles comparisons, Python >= 3.10.

No package manager, network client, telemetry or background service. Inspect and
render only trusted .blend files in a trusted environment. --disable-autoexec is
defence in depth and is not a sandbox. The script does not save a .blend file.
"""
import argparse, csv, hashlib, json, os, platform, re, shutil, struct, subprocess
import sys, tempfile
from pathlib import Path

KARORI="9146194266ba9951ca74d0ea040716c684bb238874b84b7b21732fb128f57f26"
OIDN="3b2dd13b008d1d98f56646d4d4f46a17ae5cf07d9a1cbc260ef03aa5e0455363"
ENGINE=r'''"""Local Blender workbench, used by Game3D.py. No network or installs."""
import bpy,math,random,sys,json,time
from pathlib import Path
from math import sin,cos,pi
args=json.loads(sys.argv[sys.argv.index('--')+1])
sc=bpy.context.scene
out=Path(args['out'])
def save(file,o):
    (out/file).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def inspect():
    """Record optical and animation evidence without rewriting the input scene."""
    camera=sc.camera
    frames=sorted(set([sc.frame_start,sc.frame_end,sc.frame_current]+[round(sc.frame_start+(sc.frame_end-sc.frame_start)*t/6) for t in range(1,6)]))
    start=sc.frame_current
    samples=[]
    for fr in frames:
        sc.frame_set(fr)
        camera=sc.camera
        samples.append({'frame':fr,'camera':camera.name if camera else None,'camera_matrix':[list(row) for row in camera.matrix_world] if camera else None,
        'lens_mm':camera.data.lens if camera and camera.type=='CAMERA' else None,
        'animated_objects':sum(1 for o in sc.objects if o.animation_data and o.animation_data.action)})
    sc.frame_set(start)
    camera=sc.camera
    imgs=[dict(name=i.name,px=list(i.size),packed=bool(i.packed_file),space=i.colorspace_settings.name) for i in bpy.data.images if i.source=='FILE' and i.users]
    return dict(blender=bpy.app.version_string,engine=sc.render.engine,units=sc.unit_settings.system,objects=len(sc.objects),meshes=sum(o.type=='MESH' for o in sc.objects),
     materials=len(bpy.data.materials),textures=imgs,rigs=[dict(name=o.name,bones=len(o.data.bones)) for o in sc.objects if o.type=='ARMATURE'],
     shape_key_objects=sum(bool(getattr(o.data,'shape_keys',None)) for o in sc.objects),
     camera=camera.name if camera else None,fps=sc.render.fps/sc.render.fps_base,frame=start,keys=samples)
def bark():
    m=bpy.data.materials.new('Tī kōuka | grey cork and fissures');m.use_nodes=True
    tree=m.node_tree
    def node(typ,x,y):
        n=tree.nodes.new('ShaderNode'+typ);n.location=(x,y);return n
    def connect(src,idx,dest,name):
        tree.links.new(src.outputs[idx],dest.inputs[name])
    def value(n,k,v):n.inputs[k].default_value=v
    p=tree.nodes.get('Principled BSDF')
    tc=node('TexCoord',-1400,0)
    v=node('VectorMath',-1180,120);v.operation='MULTIPLY';connect(tc,'Object',v,0);value(v,1,(1,1,.25))
    n=node('TexNoise',-960,90);connect(v,0,n,0)
    for k,x in [('Scale',38),('Detail',4.8),('Roughness',.72),('Distortion',.44)]:value(n,k,x)
    f=node('TexVoronoi',-960,-260);f.feature='DISTANCE_TO_EDGE';connect(v,0,f,0);value(f,'Scale',57)
    g=node('Math',-750,-260);g.operation='MULTIPLY';value(g,1,6.7);g.use_clamp=True;connect(f,0,g,0)
    mix=node('Math',-570,0);mix.operation='MULTIPLY_ADD';connect(g,0,mix,0);value(mix,1,.19);connect(n,0,mix,2)
    r=node('ValToRGB',-340,140);connect(mix,0,r,0)
    elements=r.color_ramp.elements
    for e,at,c in [(elements[0],.41,(.033,.029,.024,1)),(elements[1],.83,(.149,.136,.099,1)),(elements.new(.645),.645,(.079,.072,.061,1))]:
        e.position=at;e.color=c
    bump=node('Bump',-305,-170);value(bump,'Distance',.009);value(bump,'Strength',.47)
    connect(mix,0,bump,'Height');connect(bump,0,p,'Normal');connect(r,0,p,'Base Color');value(p,'Roughness',.78)
    return m
def karori_trees():
    # The outer process checks the source hash. Scope is the five original plants
    # beside the library and on the street, excluding street furniture and timber poles.
    from mathutils import Vector
    m=bark()
    joints=[(.106,-.039,.123),(-.095,.05,-.179),(-.03,.02,.16),(.13,.08,-.16),(-.09,-.06,-.29)]
    names=['Pole.%03d'%n for n in range(209,229)]
    trunks=[sc.objects.get(n) for n in names]
    if any(not o or o.type!='MESH' or len(o.data.vertices)!=20 or not o.active_material or o.active_material.name!='Oiled oak' for o in trunks):
        raise ValueError('This scene does not match the Karori tree selection.')
    for ix,o in enumerate(trunks):
        old=o.data;lower,upper=old.vertices[0].co,old.vertices[10].co
        sides=44;rows=56;vs=[];faces=[];phase=ix*3.765
        inv=o.matrix_world.to_3x3().inverted()
        delta=inv @ Vector(joints[ix//4])
        bias=inv @ Vector((.068*cos(phase*1.9),.056*sin(phase*.81),.035*sin(phase)))
        for j in range(rows+1):
            t=j/rows;z=lower.z+(upper.z-lower.z)*t
            rad=lower.x*(1-t)+upper.x*t
            # Move the fork without detaching either end or changing the leaf anchor.
            offset=delta*(t if ix%4==0 else 1-t)+bias*(sin(pi*t)**2)
            if ix%4:rad*=.922+.095*sin(phase*.76)
            for k in range(sides):
                a=k*2*pi/sides
                l=rad*(1+.049*sin(a*5+phase+z*3)+.039*sin(a*8+.45*sin(z*10)+phase*3)+.018*sin(a*15+z*5+phase))
                l*=1+.024*cos(58*z+sin(a*2+phase)*1.31)+.04*cos(9*z+phase)+.12*math.exp(-t*8)
                l*=1+(.21 if ix%4==0 else .088)*math.exp(-((t-.91)/.084)**2)
                vs.append((offset.x+l*cos(a)+sin(pi*t)*.043*sin(phase+z*3.4),offset.y+l*sin(a)+sin(pi*t)*.036*cos(phase+z*3),z+offset.z))
                if j>0:
                    a0=sides*(j-1)+k;a1=sides*(j-1)+(k+1)%sides
                    faces.append((a0,a1,a1+sides,a0+sides))
        faces+= [tuple(reversed(range(sides))),tuple(range(sides*rows,sides*(rows+1)))]
        mesh=bpy.data.meshes.new('Branch %02d'%ix);mesh.from_pydata(vs,[],faces);mesh.update()
        for poly in mesh.polygons:poly.use_smooth=(len(poly.vertices)==4)
        o.data=mesh;mesh.materials.append(m)
    # A sparse skirt of old leaf blades at each of the original 15 branch tips.
    r=random.Random(3998)
    dry=[]
    for col in [(0.112,0.069,0.029,1),(0.06,0.043,0.018,1),(.17,.116,.062,1)]:
        leaf=bpy.data.materials.new('Tī kōuka | old leaf')
        leaf.use_nodes=True
        stem=leaf.node_tree.nodes.get('Principled BSDF')
        stem.inputs['Base Color'].default_value=col
        stem.inputs['Roughness'].default_value=.71
        dry.append(leaf)
    for ix,o in enumerate(trunks):
        if ix%4==0:continue
        vs=[];fs=[];mats=[]
        x,y,z=o.matrix_world @ Vector((0,0,o.data.vertices[-1].co.z))
        for j in range(r.randint(13,24)):
            a=r.uniform(0,2*pi);length=r.uniform(.31,.67)
            curl=r.uniform(-.64,.64);reach=r.uniform(.078,.23)
            w=r.uniform(.009,.024);mat=r.randrange(3);rise=r.uniform(.18,.31);tz=r.uniform(-.09,.01)
            for k in range(9):
                t=k/8;d=.017+reach*sin(t*pi*.74);u=a+curl*t
                for side in [-1,1]:
                    b=side*w*(1-t**1.4)
                    vs.append((x+cos(u)*d+sin(u)*b+.047*t*t,y+sin(u)*d-cos(u)*b,z+tz+rise*t-(length+rise)*t**1.72+.35*b))
                if k:
                    i=len(vs);fs.append((i-4,i-3,i-1,i-2));mats.append(mat)
        mesh=bpy.data.meshes.new('Crown');mesh.from_pydata(vs,[],fs);mesh.update()
        for mat in dry:mesh.materials.append(mat)
        for poly,slot in zip(mesh.polygons,mats):poly.material_index=slot
        leaf=bpy.data.objects.new('Tī kōuka | skirt',mesh);sc.collection.objects.link(leaf)
    return names
def render(label):
    if args['frame'] is not None:sc.frame_set(args['frame'])
    cam=sc.camera
    if cam is None or cam.type!='CAMERA':raise ValueError('Set an active camera first.')
    if cam.data.type not in {'PERSP','ORTHO'}:raise ValueError('Select a perspective or orthographic camera for diagnostic comparison.')
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=args['spp'];sc.cycles.seed=42
    sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False
    sc.render.use_persistent_data=False
    sc.render.resolution_x=args['width'];sc.render.resolution_y=args['height']
    sc.render.resolution_percentage=100;sc.render.use_stamp=False;sc.render.use_border=False
    sc.render.use_compositing=False;sc.render.use_sequencer=False
    sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='32';sc.render.image_settings.exr_codec='ZIP'
    sc.render.image_settings.color_mode='RGBA'
    for v in sc.view_layers:v.cycles.denoising_store_passes=True
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0;sc.view_settings.gamma=1
    sc.render.filepath=str(out/(label+'.exr'))
    stamp=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    duration=round(time.perf_counter()-stamp,3)
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='16'
    bpy.data.images['Render Result'].save_render(filepath=str(out/(label+'-raw.png')),scene=sc)
    focus=cam.data.dof.focus_object
    return dict(projection=[cam.data.type,cam.data.ortho_scale if cam.data.type=='ORTHO' else None],
      shift=[cam.data.shift_x,cam.data.shift_y],sensor_fit=cam.data.sensor_fit,
      pixel_aspect=[sc.render.pixel_aspect_x,sc.render.pixel_aspect_y],
      look=sc.view_settings.look,gamma=sc.view_settings.gamma,display=sc.display_settings.display_device,
      dof=[cam.data.dof.use_dof,cam.data.dof.focus_distance,cam.data.dof.aperture_fstop,cam.data.dof.aperture_blades,
      list(focus.matrix_world.translation) if focus else None],
      clip=[cam.data.clip_start,cam.data.clip_end],motion_blur=sc.render.use_motion_blur,shutter=sc.render.motion_blur_shutter,
      name=label,seconds=duration,frame=sc.frame_current,camera=cam.name,lens=cam.data.lens,sensor=cam.data.sensor_width,
      transform=[list(row) for row in cam.matrix_world],resolution=[sc.render.resolution_x,sc.render.resolution_y],
      engine=sc.render.engine,spp=sc.cycles.samples,seed=sc.cycles.seed,exposure=sc.view_settings.exposure,view=sc.view_settings.view_transform)
info=inspect();save('scene.json',info)
if args['action']!='inspect':
    if args['action']=='pair':
        a=render('before');selection=karori_trees();b=render('after')
        if {k:v for k,v in a.items() if k not in ('name','seconds')}!={k:v for k,v in b.items() if k not in ('name','seconds')}:raise ValueError('Pair settings drifted')
        save('frames.json',{'frames':[a,b],'selection':selection})
    else:save('frames.json',{'frames':[render('render')]})
'''

def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def exe(name):
    if not name: return None
    if Path(name).is_absolute():
        f=Path(name)
        if os.name=='nt' and f.suffix.lower()!='.exe':return None
        return str(f) if f.is_file() and os.access(f,os.X_OK) else None
    if name not in ('blender','ffmpeg','node','nvidia-smi','lspci'):
        raise ValueError('Use an absolute path to Blender')
    # Do not use an executable from the working directory or a relative PATH entry.
    for item in os.get_exec_path():
        p=Path(item.strip('"'))
        if not p.is_absolute() or p.resolve()==Path.cwd().resolve():continue
        f=p/(name+'.exe' if os.name=='nt' else name)
        if f.is_file() and os.access(f,os.X_OK):return str(f)
    if name=='blender':
        if sys.platform=='darwin':
            return exe('/Applications/Blender.app/Contents/MacOS/Blender')
        if os.name=='nt':
            root=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Blender Foundation'
            opts=sorted(root.glob('Blender */blender.exe'),reverse=True)
            if opts:return str(opts[0])
    return None

def query(*args):
    if not args[0]:return ''
    try:
        p=subprocess.run(args,capture_output=True,timeout=15,stdin=subprocess.DEVNULL)
        return p.stdout.decode('utf-8','replace').strip() if p.returncode==0 else ''
    except (OSError,subprocess.TimeoutExpired):return ''

def nvidia_list(table):
    cards=[]
    for row in csv.reader(table.splitlines(),skipinitialspace=True):
        if len(row)!=4:continue
        name,total,free,driver=map(str.strip,row)
        cards.append(dict(name=name,vram_mib=int(total) if total.isdigit() else None,
            free_mib=int(free) if free.isdigit() else None,driver=driver,source='nvidia-smi'))
    return cards

def probe(blender):
    system=platform.system()
    cores=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count()
    mem=None
    cpu=platform.processor() or None
    labels=[]
    if system=='Windows':
        ps=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
        code="""[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new();
        $x=@{ cpu=(Get-CimInstance Win32_Processor|Select-Object -First 1).Name;
        mem=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;
        labels=@(Get-CimInstance Win32_VideoController|ForEach-Object { $_.Name }) };
        $x|ConvertTo-Json -Compress"""
        report=query(str(ps),'-NoLogo','-NoProfile','-NonInteractive','-Command',code)
        if report:
            try:
                d=json.loads(report.lstrip('\ufeff'))
                cpu=d.get('cpu') or cpu
                mem=d.get('mem')
                labels=d.get('labels') or []
            except (ValueError,AttributeError):pass
    elif system=='Linux':
        def field(file,key):
            try:
                for l in Path(file).read_text().splitlines():
                    if l.startswith(key) and ':' in l:return l.split(':',1)[1].strip()
            except OSError:pass
        cpu=field('/proc/cpuinfo','model name') or cpu
        m=field('/proc/meminfo','MemTotal')
        if m:mem=int(m.split()[0])*1024
        labels=[s.split(': ',1)[-1] for s in query(exe('lspci')).splitlines()
                if re.search(r'VGA compatible controller|3D controller|Display controller',s)]
    elif system=='Darwin':
        cpu=query('/usr/sbin/sysctl','-n','machdep.cpu.brand_string') or cpu
        mem=query('/usr/sbin/sysctl','-n','hw.memsize') or None
        try:
            labels=[g.get('sppci_model') for g in json.loads(query('/usr/sbin/system_profiler','SPDisplaysDataType','-json'))['SPDisplaysDataType']]
        except (ValueError,KeyError,TypeError):pass
    cards=nvidia_list(query(exe('nvidia-smi'),'--query-gpu=name,memory.total,memory.free,driver_version','--format=csv,noheader,nounits'))
    smi_count=len(cards)
    for name in labels:
        if name and smi_count>0 and 'nvidia' in name.lower():
            smi_count-=1
            continue
        if name:
            cards.append(dict(name=name,vram_mib=None,free_mib=None,driver=None,source='OS'))
    def version(tool,flag):
        result=query(exe(tool),flag)
        return result.splitlines()[0][:120] if result else None
    return dict(schema='game3d/v1',platform=system,arch=platform.machine(),cpu=cpu,logical_cpus=cores,
        ram_gib=round(float(mem)/2**30,2) if mem else None,free_disk_gib=round(shutil.disk_usage('.').free/2**30,2),
        gpus=cards,python=platform.python_version(),blender=version(blender,'--version'),ffmpeg=version('ffmpeg','-version'),
        node=version('node','--version'),note='Unknown values are null. GPU memory is per device. No serial numbers or file paths collected.')

def check_asset(f):
    """Metadata only. Do not load external buffers, images or interpreters."""
    cap=32*1024*1024
    length=f.stat().st_size
    with f.open('rb') as src:
        if f.suffix.lower()=='.glb':
            magic,version,size,n,kind=struct.unpack('<4sIII4s',src.read(20))
            if magic!=b'glTF' or version!=2 or size!=length or kind!=b'JSON' or n>length-20 or n%4:
                raise ValueError('Invalid GLB v2 header')
        elif f.suffix.lower()=='.gltf':n=length
        else:raise ValueError('Expected .glb or .gltf')
        if n>cap:raise ValueError('JSON chunk over 32 MiB')
        doc=json.loads(src.read(n).decode('utf-8-sig'))
    if doc.get('asset',{}).get('version')!='2.0':raise ValueError('Expected glTF 2.0')
    counts={k:len(doc.get(k,[])) for k in ('meshes','nodes','materials','images','skins','animations','cameras')}
    uris=[row['uri'] for k in ('buffers','images') for row in doc.get(k,[]) if 'uri' in row]
    ext=[uri for uri in uris if not uri.lower().startswith('data:')]
    modes=set()
    triangles=0
    for mesh in doc.get('meshes',[]):
        for p in mesh.get('primitives',[]):
            mode=p.get('mode',4)
            modes.add(mode)
            ix=p.get('indices',p.get('attributes',{}).get('POSITION'))
            if ix is None or type(ix)!=int or ix<0:raise ValueError('Missing primitive accessor')
            count=doc['accessors'][ix]['count']
            triangles+=count//3 if mode==4 else max(0,count-2) if mode in (5,6) else 0
    codecs={'KHR_draco_mesh_compression','EXT_meshopt_compression','KHR_meshopt_compression','KHR_texture_basisu'}
    extensions=sorted(set(doc.get('extensionsRequired',[])+doc.get('extensionsUsed',[])))
    return dict(schema='game3d/asset/v1',sha256=digest(f),bytes=length,counts=counts,mesh_triangles=triangles,
        primitive_modes=sorted(modes),joints_per_skin=[len(s.get('joints',[])) for s in doc.get('skins',[])],
        animation_channels=[len(a.get('channels',[])) for a in doc.get('animations',[])],
        external_uris=len(ext),remote_uris=sum(bool(re.match(r'^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)',s)) for s in ext),
        extensions=extensions,check_local_decoders=sorted(codecs.intersection(extensions)),
        note='Metadata only. Counts exclude instancing. URI scan covers buffers and images. Test actual playback offline.')

def emit(data,file):
    raw=json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    if file:
        with file.open('x',encoding='utf-8') as o:o.write(raw)
        print('Wrote',file)
    else:print(raw,end='')

def run_blender(a):
    source=a.source.resolve(strict=True)
    if source.suffix.lower()!='.blend' or not source.is_file():raise ValueError('Expected a trusted .blend file')
    before=digest(source)
    if a.action=='pair' and before!=KARORI:raise ValueError('Pair needs original Karori.blend. Use render for other projects.')
    binary=exe(a.blender)
    if not binary:raise ValueError('Cannot find Blender. Supply an absolute --blender path.')
    denoiser=None
    if getattr(a,'oidn',None):
        denoiser=a.oidn.read_bytes()
        if hashlib.sha256(denoiser).hexdigest()!=OIDN:raise ValueError('Expected the original Karori denoise.py')
    if a.out.is_symlink() or a.out.exists():raise ValueError('Use a new directory for the output')
    out=a.out.resolve()
    settings=dict(action=a.action,out=str(out))
    if a.action!='inspect':
        if not (64<=a.width<=8192 and 1<=a.spp<=4096):raise ValueError('Width 64–8192, samples 1–4096')
        height=a.height if a.height is not None else round(a.width*9/16)
        if not 32<=height<=8192:raise ValueError('Height 32–8192')
        if a.action=='pair' and (height*16!=a.width*9 or a.frame not in (44,None)):
            raise ValueError('Karori pair requires 16:9, frame 44')
        settings.update(width=a.width,height=height,frame=44 if a.action=='pair' else a.frame,spp=a.spp)
    if not 1<=a.threads<=1024:raise ValueError('Threads outside 1–1024')
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as temp, (out/'run.log').open('w',encoding='utf-8') as log:
        def call(cmd):
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,stdin=subprocess.DEVNULL)
        engine=Path(temp)/'scene_check.py'
        engine.write_text(ENGINE,encoding='utf-8')
        call([binary,'-b','--factory-startup','--disable-autoexec',str(source),'-t',str(a.threads),
              '--python-exit-code','1','--python',str(engine),'--',json.dumps(settings)])
        if denoiser:
            helper=Path(temp)/'clean.py'
            helper.write_bytes(denoiser)
            for r in json.loads((out/'frames.json').read_text(encoding='utf-8'))['frames']:
                name=r['name']
                call([sys.executable,str(helper),str(out/(name+'.exr')),str(out/(name+'-clean.exr')),
                    str(out/(name+'.png')),'--blender',binary])
    if digest(source)!=before:raise ValueError('Source changed during execution')
    with (out/'scene.json').open(encoding='utf-8') as fp:
        if not json.load(fp).get('blender'):raise ValueError('Incomplete scene information')
    if a.action!='inspect':
        expected=['before','after'] if a.action=='pair' else ['render']
        items=json.loads((out/'frames.json').read_text(encoding='utf-8'))['frames']
        if [r['name'] for r in items]!=expected:raise ValueError('Incomplete frame metadata')
        for name in expected:
            suffixes=['-raw.png','.exr'] + (['-clean.exr','.png'] if denoiser else [])
            for suffix in suffixes:
                path=out/(name+suffix)
                signature=b'\x89PNG\r\n\x1a\n' if suffix.endswith('.png') else b'\x76\x2f\x31\x01'
                with path.open('rb') as stream:
                    if stream.read(len(signature))!=signature or path.stat().st_size<64:
                        raise ValueError('Invalid image '+path.name)
    emit(dict(source_sha256=before,tool_sha256=digest(Path(__file__)),action=a.action,threads=a.threads,
              oidn_helper_sha256=OIDN if denoiser else None,files={p.name:digest(p) for p in out.iterdir() if p.is_file()}),out/'evidence.json')

def main():
    p=argparse.ArgumentParser(description='Game3D | Local checks only. Never open an untrusted .blend file.')
    sub=p.add_subparsers(dest='action',required=True)
    for name,desc in [('probe','CPU, RAM, GPU, free space and tools'),('asset','glTF 2.0 metadata and external resources'),
                      ('inspect','Check a trusted Blender scene and sample its timeline'),('render','Render a trusted scene with Cycles CPU'),
                      ('pair','Reproduce the Karori tree comparison, original file only')]:
        q=sub.add_parser(name,help=desc)
        if name!='probe':q.add_argument('source',type=Path)
        report=name in ('asset','probe')
        q.add_argument('--out',type=Path,required=not report,help='New JSON file' if report else 'New output directory')
        if name!='asset':q.add_argument('--blender',default='blender',help='Absolute path to trusted Blender binary')
        if not report:q.add_argument('--threads',default=min(8,os.cpu_count() or 1),type=int)
        if name in ('render','pair'):
            q.add_argument('--width',default=832,type=int)
            q.add_argument('--height',type=int,help='Default 16:9')
            q.add_argument('--frame',type=int)
            q.add_argument('--spp',default=6,type=int,help='Samples per pixel')
            q.add_argument('--oidn',type=Path,nargs='?',const=Path(__file__).with_name('denoise.py'),help='Use the included OIDN helper with existing Python deps. Optional path to identical helper.')
    a=p.parse_args()
    if a.action=='probe':emit(probe(a.blender),a.out)
    elif a.action=='asset':emit(check_asset(a.source),a.out)
    else:run_blender(a)

if __name__=='__main__':
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8',errors='backslashreplace')
    try:main()
    except subprocess.CalledProcessError as e:sys.exit(f'External tool returned {e.returncode}. Check run.log.')
    except (OSError,ValueError,struct.error,KeyError,IndexError,TypeError,AttributeError,RecursionError) as e:sys.exit(f'Game3D: {e}')
