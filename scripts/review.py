"""Make a self-contained A/B review from two render directories or two browser runs.
Requires Python 3.10+ only. Inputs must come from a trusted local project.
Metadata verification guards against accidental drift. It does not authenticate files.
"""
from pathlib import Path
import argparse,base64,hashlib,json,struct,math,sys,statistics

def require(condition,reason):
    if not condition:raise ValueError(reason)

def digest_bytes(data):return hashlib.sha256(data).hexdigest()

def blob(p):
    require(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024**2,'Missing, linked or oversized file '+p.name)
    return p.read_bytes()

def read(p):return json.loads(blob(p).decode('utf-8-sig'))

def dimensions(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n') and data[12:16]==b'IHDR':
        return ('png',*struct.unpack('>II',data[16:24]))
    if data.startswith(b'\xff\xd8'):
        i=2
        while i+8<len(data) and data[i]==255:
            mark=data[i+1]
            if mark in (192,193,194):
                h,w=struct.unpack('>HH',data[i+5:i+9])
                return ('jpeg',w,h)
            n=int.from_bytes(data[i+2:i+4],'big')
            require(n>=2,'JPEG marker length')
            i+=n+2
    raise ValueError('Use RGB JPEG or PNG')

def image(p,sha=None):
    data=blob(p);actual=digest_bytes(data)
    if sha is not None:require(actual==sha,'Image digest mismatch for '+p.name)
    typ,w,h=dimensions(data)
    require(1<=w<=12000 and 1<=h<=12000,'Invalid image size')
    return dict(width=w,height=h,sha256=actual,url='data:image/'+typ+';base64,'+base64.b64encode(data).decode('ascii'))

def add_pair(pairs,name,a,b,note):
    require(a['width']==b['width'] and a['height']==b['height'],'Image size mismatch')
    pairs.append(dict(name=name,a=a,b=b,note=note,identical=a['sha256']==b['sha256']))

def render(folder):
    log=read(folder/'evidence.json')
    require(log['action']=='render','Compare two individual render directories')
    for k in ('scene.json','frames.json'):
        require(digest_bytes(blob(folder/k))==log['files'][k],'Digest mismatch for '+k)
    frames=read(folder/'frames.json')['frames']
    require(len(frames)==1 and frames[0]['name']=='render','Expected one render')
    data=frames[0]
    fields=('camera','frame','lens','sensor','transform','resolution','engine','spp','seed','exposure','view')
    settings={k:data[k] for k in fields}
    for k in ('projection','shift','sensor_fit','pixel_aspect','look','gamma','display','dof','motion_blur','shutter','clip'):
        if k in data:settings[k]=data[k]
    settings.update(blender=read(folder/'scene.json')['blender'],oidn=log['oidn_helper_sha256'])
    name='render.png' if settings['oidn'] else 'render-raw.png'
    img=image(folder/name,log['files'][name])
    require([img['width'],img['height']]==data['resolution'],'Image vs resolution mismatch')
    return settings,img,dict(source_sha256=log['source_sha256'],seconds=data['seconds'],tool_sha256=log['tool_sha256'])

def browser(folder):
    report=read(folder/'play.json')
    require(report['schema']=='game3d/play/v1' and report['passed'] is True,'Browser run failed or unsupported')
    runs=report['runs'];options=report['options']
    require(len(runs)==options['rounds']>0,'Missing rounds')
    med={}; shots={}
    fields=('platform','architecture','options','plan','runner_sha256')
    settings={k:report[k] for k in fields}
    settings['chromium']=runs[0]['chromium']
    for i,r in enumerate(runs,1):
        path=folder/('run-%02d'%i)
        require(not path.is_symlink() and r==read(path/'checks.json'),'Inconsistent per-run record')
        require(r['passed'] is True and not r['issues'] and r['chromium']==settings['chromium'],'Failed, inconsistent or unclean run')
        require(len(r['actions'])==len(settings['plan']) and all(v['passed'] is True for v in r['actions']),'Incomplete action run')
        for name,s in r['shots'].items():
            file='shot-'+name+'.jpg'
            require(file==s['file'] and Path(file).name==file,'Invalid screenshot path')
            img=image(path/file,s['sha256'])
            if i==1:shots[name]=img
            else:require(name in shots,'Missing matching screenshot step')
        for key,m in r['measurements'].items():
            file='intervals-'+key+'.json'
            require(file==m['file'] and Path(file).name==file,'Invalid sample path')
            raw=blob(path/file)
            require(digest_bytes(raw)==m['sha256'],'Sample digest mismatch')
            seq=json.loads(raw);n=len(seq)
            require(n==m['intervals']>0 and all(math.isfinite(v) and v>=0 for v in seq),'Invalid sample values')
            require(sum(seq)>=options['seconds']*1000-1,'Short sample')
            series=sorted(seq)
            med.setdefault(key,[]).append([round(series[math.ceil(n*p)-1],3) for p in (.50,.95,.99)]+[sum(v>100 for v in seq)])
    for key,r in med.items():
        require(len(r)==len(runs),'Missing measurements')
        med[key]=[statistics.median(v) for v in zip(*r)]
    return settings,shots,dict(game_sha256=report['game_sha256'],bytes=report['bytes'],assertions_per_run=[r['assertions'] for r in runs],
            median_load_event_ms=round(statistics.median(r['load_event_ms'] for r in runs),2),measurements=med)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('a',type=Path);p.add_argument('b',type=Path)
    p.add_argument('--name',default='Game3D')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--first',default=None,help='Name of the initial shot or supplemental still')
    p.add_argument('--note',action='append',default=[],help='Repeat for observations and remaining limitations')
    p.add_argument('--still',nargs=3,action='append',default=[],metavar=('LABEL','OLD','NEW'),help='Extra same-size local PNG or JPEG, camera not verified')
    a=p.parse_args()
    require(a.out.suffix.lower()=='.html','Use an HTML output')
    pairs=[];rows=[]
    if (a.a/'play.json').is_file():
        left,A,l=browser(a.a);right,B,r=browser(a.b)
        require(list(A)==list(B) and set(l['measurements'])==set(r['measurements']),'Different checkpoints')
        for name in A:
            add_pair(pairs,name,A[name],B[name],'相同测试步骤 · 取第一轮截图 · 动画时刻可能不同')
        o=left['options']
        graphics={'default':'默认图形','software':'软件渲染','canvas':'禁用 WebGL'}[o['graphics']]
        mode='减少动态效果' if o['reduced_motion'] else '正常动效'
        label=f"Chromium {left['chromium']} · {o['width']} × {o['height']} · {graphics} · {mode} · {o['rounds']} 轮"
        rows=[['HTML 字节数',l['bytes'],r['bytes']],['加载事件中位数 · ms',l['median_load_event_ms'],r['median_load_event_ms']]]
        for k in l['measurements']:
            for i,item in enumerate(['P50 · ms','P95 · ms','P99 · ms','超过 100 ms 的次数']):
                rows.append([{'title':'首页','level':'关卡','idle':'静置','home':'首页'}.get(k,k)+' / '+item,l['measurements'][k][i],r['measurements'][k][i]])
        info='各轮主线程回调间隔的分位数取中位数。加载事件只反映文档加载。没有测量显卡帧率或输入到显示延迟。'
        if l['measurements']:info+=f" 每段预热 {o['warmup']} 秒，采集至少 {o['seconds']} 秒。"
        else:info+=' 没有采集帧间隔。'
    else:
        left,A,l=render(a.a);right,B,r=render(a.b)
        add_pair(pairs,'相机视角',A,B,'已核对记录的相机参数和取样条件 · 灯光与物体仍需人工检查')
        label=f"{left['engine']} · {left['spp']} spp · {left['lens']} mm · "+('OIDN' if left['oidn'] else '未降噪')+' · '+left['view']
        rows=[['渲染与 EXR 写盘 · s',l['seconds'],r['seconds']]]
        info='每版一次，未计外部降噪。耗时不代表实时游戏帧率。'
    diff=[key for key in sorted(left.keys()|right.keys()) if left.get(key)!=right.get(key)]
    require(not diff,'Comparison blocked. Mismatched settings: '+', '.join(diff))
    for label_added,old,new in a.still:
        add_pair(pairs,label_added,image(Path(old)),image(Path(new)),'补充图 · 已核对尺寸 · 机位与时间由制作者确认')
    require(pairs,'Supply at least one shot')
    details=dict(settings=left,before=l,after=r,images=[dict(label=t['name'],a=t['a']['sha256'],b=t['b']['sha256']) for t in pairs])
    labels=[pair['name'] for pair in pairs]
    require(len(labels)==len(set(labels)),'Checkpoint names must be unique')
    first=labels.index(a.first) if a.first is not None else 0
    model=dict(first=first,title=a.name,notes=a.note,checks=details,pairs=pairs,rows=rows,label=label,info=info)
    doc=(Path(__file__).parent.parent/'references'/'review.html').read_text(encoding='utf-8')
    raw=json.dumps(model,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e')
    require(doc.count('@@MODEL@@')==1,'Missing report template')
    with a.out.open('x',encoding='utf-8') as fp:fp.write(doc.replace('@@MODEL@@',raw))
    print('Wrote',a.out)
if __name__=='__main__':
    try:main()
    except (IndexError,ValueError,KeyError,TypeError,struct.error,OSError) as e:sys.exit('Review: '+str(e))
