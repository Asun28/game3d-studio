"""Run a trusted single-file HTML game offline. Python >= 3.10 and Playwright.
A plan is a JSON array. Use explicit actions and observable assertions, no JS.
No installation, site publication, or permanent browser profile.
"""
import argparse,hashlib,json,math,os,platform,re,statistics,sys,time
from pathlib import Path
from urllib.parse import urlsplit

def fingerprint(path):
    with path.open("rb") as stream:
        h=hashlib.sha256()
        for b in iter(lambda:stream.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def write(file,obj):
    with file.open('x',encoding='utf-8') as fp:
        json.dump(obj,fp,ensure_ascii=False,indent=2,allow_nan=False)
        fp.write('\n')

def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError('Duplicate step key '+k)
        obj[k]=v
    return obj

def physical_key(key):
    if re.fullmatch('[A-Za-z]',key):return 'Key'+key.upper()
    if re.fullmatch('[0-9]',key):return 'Digit'+key
    if key in ('Shift','Alt','Control','Meta'):return key+'Left'
    return key

def validate_plan(steps,width=4096,height=4096,touch=None):
    if not isinstance(steps,list) or not (1<=len(steps)<=300):raise ValueError('Use 1..300 steps')
    shots=set();held={}
    for step in steps:
        if not isinstance(step,dict) or len(step)!=1: raise ValueError('Each step is one JSON key')
        op,v=next(iter(step.items()))
        if op in ('tap','tap_at') and touch is False:raise ValueError(op+' requires --touch')
        if op=='wait_ms':
            if type(v)!=int or not 0<=v<=15000:raise ValueError('wait_ms outside 0..15000')
        elif op in ('text','exact','attribute'):
            count=3 if op=='attribute' else 2
            if (not isinstance(v,list) or len(v)!=count or not all(isinstance(s,str) for s in v)
                    or not v[0].strip() or (op!='attribute' and not v[1].strip())):
                raise ValueError(op+' needs a selector and expected value, with the attribute name between if applicable')
            if op=='attribute' and not re.fullmatch(r'[A-Za-z_:][A-Za-z0-9_.:-]*',v[1]):
                raise ValueError('Invalid attribute name')
        elif op in ('click_at','tap_at'):
            if (not isinstance(v,list) or len(v)!=2 or not all(type(n)==int for n in v)
                    or not (0<=v[0]<width and 0<=v[1]<height)):
                raise ValueError(op+' needs integer [x,y] inside the viewport')
        elif op=='reload':
            if v is not True or held:raise ValueError('reload needs true and no held keys')
        elif op in ('down','up'):
            if not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9]{1,40}|[^\s+]',v):
                raise ValueError(op+' needs one key, e.g. KeyW')
            key=physical_key(v)
            if op=='down':
                if key in held:raise ValueError('Already holding '+v)
                held[key]=v
            elif held.pop(key,None)!=v:raise ValueError('No matching down for '+v)
        elif op in ('click','tap','visible','hidden','enabled','key','shot','sample'):
            if not isinstance(v,str) or not v.strip() or len(v)>400:raise ValueError('Empty or very long step')
            if op=='key' and any(physical_key(k) in held for k in v.split('+')):
                raise ValueError('Release held keys before pressing them')
            if op in ('shot','sample'):
                if not v.isascii() or not v.replace('-','').replace('_','').isalnum() or len(v)>48 or v.lower() in shots:raise ValueError('Use unique short ASCII names for samples and shots')
                shots.add(v.lower())
        else:raise ValueError('Unknown action '+str(op))
    if held:raise ValueError('Missing up for '+', '.join(held.values()))
    return steps

def observe(loc,op,v,row,timeout):
    # Keep the exact value that satisfied the assertion, even on a changing HUD.
    deadline=time.monotonic()+timeout/1000
    def left():return max(1,math.ceil((deadline-time.monotonic())*1000))
    def normal(s):return ' '.join(s.replace('\u200b','').replace('\xad','').split())
    if op=='text' and not normal(v[-1]):raise ValueError('Empty normalised text')
    actual=None
    while time.monotonic()<deadline:
        loc.wait_for(state='visible',timeout=left())
        if op=='attribute':actual=loc.get_attribute(v[1],timeout=left())
        elif op=='text':actual=loc.text_content(timeout=left()) or ''
        else:actual=loc.inner_text(timeout=left())
        row['observed']=None if actual is None else actual[:460]
        if (normal(v[-1]) in normal(actual) if op=='text' else actual==v[-1]):return
        if left()<=5:break
        loc.page.wait_for_timeout(min(40,left()))
    raise AssertionError(f'{op} expected {v[-1][:150]!r}, observed {str(actual)[:150]!r}')

def stats(series):
    values=sorted(series)
    def p(k):return round(values[math.ceil(k*len(values))-1],3)
    return dict(intervals=len(values),elapsed_ms=round(sum(values),3),
        p50_ms=p(.50),p95_ms=p(.95),p99_ms=p(.99),max_ms=round(max(values),3),
        over_100ms=sum(v>100 for v in values),callbacks_s=round(1000*len(values)/sum(values),3))

def sample(page,sec,warm):
    # Use the document clock, without calling any game internals.
    if warm:page.wait_for_timeout(warm*1000)
    handle=page.wait_for_function("""ms=>new Promise((resolve,reject)=>{
        let t0,prev,dt=[],stop=false;
        const timer=setTimeout(()=>{stop=true;reject(new Error('RAF timeout'))},ms+12000);
        function step(){
            if(stop)return;
            const t=performance.now();
            if(prev!==undefined)dt.push(t-prev);else t0=t;
            prev=t;
            if(t-t0<ms)requestAnimationFrame(step);
            else{clearTimeout(timer);resolve(dt)}
        } requestAnimationFrame(step);
    })""",arg=sec*1000,timeout=sec*1000+13000)
    vals=handle.json_value()
    handle.dispose()
    if not vals or sum(vals)<sec*1000-1: raise ValueError('Missing measurement window')
    return vals

def run(play,args,plan,out,iteration):
    folder=out/('run-%02d'%iteration)
    folder.mkdir()
    browser=p=row=None
    info=dict(iteration=iteration,actions=[],assertions=0,shots={},measurements={},issues=[],passed=False)
    issues=info['issues']
    def issue(kind,why):
        if len(issues)<40:issues.append(dict(kind=kind,detail=str(why)[:460]))
    try:
        opts=['--disable-webgl'] if args.graphics=='canvas' else (
            ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'] if args.graphics=='software' else [])
        browser=play.chromium.launch(executable_path=args.chromium or None,args=opts)
        info['chromium']=browser.version
        c=browser.new_context(offline=True,service_workers='block',accept_downloads=False,
            viewport=dict(width=args.width,height=args.height),device_scale_factor=args.dpr,
            has_touch=args.touch,reduced_motion='reduce' if args.reduced_motion else 'no-preference')
        target=args.html.resolve().as_uri()
        def request(r):
            url=urlsplit(r.url)
            if url.scheme in ('http','https','ws','wss','ftp'):
                issue('network',url.scheme+'://'+(url.hostname or 'unknown'))
            elif url.scheme=='file' and r.url.split('#')[0].split('?')[0]!=target:
                issue('extra_local_file','single-file build loaded another file')
        c.on('request',request)
        p=c.new_page();p.set_default_timeout(args.timeout)
        p.on('pageerror',lambda e:issue('javascript',e))
        p.on('console',lambda m:issue('console',m.text) if m.type=='error' else None)
        p.on('websocket',lambda ws:issue('websocket','socket attempted'))
        p.on('popup',lambda win:issue('popup','new window'))
        p.on('download',lambda dl:issue('download','file download'))
        t0=time.perf_counter()
        p.goto(target,wait_until='load')
        info['load_event_ms']=round((time.perf_counter()-t0)*1000,2)
        for i,step in enumerate(plan,1):
            op,v=next(iter(step.items()));start=time.perf_counter()
            row=dict(index=i,op=op,passed=False);info['actions'].append(row)
            if op=='key':p.keyboard.press(v)
            elif op=='down':p.keyboard.down(v)
            elif op=='up':p.keyboard.up(v)
            elif op=='click_at':p.mouse.click(*v)
            elif op=='tap_at':p.touchscreen.tap(*v)
            elif op=='reload':p.reload(wait_until='load')
            elif op=='wait_ms':p.wait_for_timeout(v)
            elif op=='shot':
                dst=folder/('shot-'+v+'.jpg')
                p.screenshot(path=str(dst),quality=95)
                info['shots'][v]=dict(file=dst.name,sha256=fingerprint(dst),
                    scroll_width=p.evaluate('document.documentElement.scrollWidth'))
            elif op=='sample':
                vals=sample(p,args.seconds,args.warmup)
                raw=folder/('intervals-'+v+'.json')
                write(raw,vals)
                info['measurements'][v]=dict(**stats(vals),file=raw.name,sha256=fingerprint(raw))
            else:
                loc=p.locator('css='+(v[0] if op in ('text','exact','attribute') else v))
                if op=='tap':
                    if not args.touch:raise ValueError('tap requires --touch')
                    loc.tap()
                elif op=='click':loc.click()
                else:
                    from playwright.sync_api import expect
                    wait=expect(loc)
                    if op=='visible':wait.to_be_visible(timeout=args.timeout)
                    elif op=='hidden':wait.to_be_hidden(timeout=args.timeout)
                    elif op=='enabled':
                        wait.to_be_visible(timeout=args.timeout)
                        wait.to_be_enabled(timeout=args.timeout)
                    elif op in ('text','exact','attribute'):
                        observe(loc,op,v,row,args.timeout)
                    else:raise ValueError('Unknown assertion '+op)
                    info['assertions']+=1
            row.update(passed=True,elapsed_ms=round((time.perf_counter()-start)*1000,2))
        p.wait_for_timeout(180)
        info['passed']=not issues
    except Exception as e:
        if row and not row['passed']:row['elapsed_ms']=round((time.perf_counter()-start)*1000,2)
        detail=str(e).replace(str(args.html.resolve()),'<game>')
        if not browser and 'Browser logs:' in detail:
            errors=[line for line in detail.splitlines() if '[err]' in line]
            detail='\n'.join([detail.splitlines()[0],*errors[-2:]])
        issue(type(e).__name__,detail)
    finally:
        if p and issues and not (row and row['op']=='sample' and not row['passed']):
            try:
                dst=folder/'failure.jpg'
                p.screenshot(path=str(dst),quality=95,timeout=min(3000,args.timeout))
                info['failure_shot']=dict(file=dst.name,sha256=fingerprint(dst))
            except Exception as e:issue('failure_capture',type(e).__name__)
        if browser:
            try:browser.close()
            except Exception as e:issue('browser_close',type(e).__name__)
        if issues:info['passed']=False
        write(folder/'checks.json',info)
    return info

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('html',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan',type=Path)
    p.add_argument('--chromium',default=os.environ.get('CHROMIUM'))
    p.add_argument('--width',type=int,default=1440)
    p.add_argument('--height',type=int,default=900)
    p.add_argument('--dpr',type=float,default=1)
    p.add_argument('--touch',action='store_true')
    p.add_argument('--reduced-motion',action='store_true')
    p.add_argument('--graphics',choices=['default','software','canvas'],default='default')
    p.add_argument('--rounds',type=int,default=1)
    p.add_argument('--seconds',type=int,default=6,help='Window for each sample step')
    p.add_argument('--warmup',type=int,default=1,help='Unrecorded seconds before each sample')
    p.add_argument('--timeout',type=int,default=20000,help='Per-action timeout in ms')
    a=p.parse_args()
    if not a.html.is_file() or a.html.suffix.lower() not in ('.html','.htm'):p.error('Choose a local HTML file')
    if a.chromium and (not Path(a.chromium).is_absolute() or not Path(a.chromium).is_file()):p.error('Provide an absolute trusted Chromium binary path')
    if not (1<=a.rounds<=10 and 1<=a.seconds<=300 and 0<=a.warmup<=180 and 1000<=a.timeout<=120000):p.error('Invalid timing parameters')
    if not all(100<=v<=4096 for v in (a.width,a.height)) or not .5<=a.dpr<=3:p.error('Invalid viewport')
    raw=json.loads(a.plan.read_text(encoding='utf-8-sig'),object_pairs_hook=unique) if a.plan else [{'wait_ms':600},{'shot':'home'}]
    plan=validate_plan(raw,a.width,a.height,a.touch)
    try:from playwright.sync_api import sync_playwright
    except ImportError:sys.exit('Python Playwright is unavailable. No runtime measurement performed.')
    if a.out.is_symlink():p.error('Use a fresh directory')
    a.out.mkdir(parents=True,exist_ok=False)
    src=fingerprint(a.html)
    report=dict(schema='game3d/play/v1',game_sha256=src,bytes=a.html.stat().st_size,
        runner_sha256=fingerprint(Path(__file__)),platform=platform.system(),architecture=platform.machine(),
        options={k:v for k,v in vars(a).items() if k not in ('html','out','plan','chromium')},plan=plan,
        scope='Plan steps only. No claim of completion beyond visible assertions.' if a.plan else 'Load smoke check only.',
        clock='Main-thread requestAnimationFrame callback intervals. Excludes warmup. Not display FPS, latency, or GPU time.')
    with sync_playwright() as play:
        runs=[run(play,a,plan,a.out,i+1) for i in range(a.rounds)]
    report['runs']=runs
    report['passed']=all(x['passed'] for x in runs) and fingerprint(a.html)==src
    if report['passed']:
        report['median_by_sample']={key:{k:statistics.median(r['measurements'][key][k] for r in runs) for k in ('p50_ms','p95_ms','p99_ms','callbacks_s','over_100ms')} for key in runs[0]['measurements']}
    write(a.out/'play.json',report)
    print(('PASS' if report['passed'] else 'FAIL'),str(a.out/'play.json'))
    return 0 if report['passed'] else 1
if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError) as e:sys.exit(str(e))
