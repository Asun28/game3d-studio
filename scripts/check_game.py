"""Run a trusted single-file HTML game offline. Python >= 3.10 and Playwright.
A plan is a JSON array. Use explicit actions and observable assertions, no JS.
No installation, site publication, or permanent browser profile.
"""
import argparse,hashlib,json,math,os,platform,statistics,sys,time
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

def validate_plan(steps):
    if not isinstance(steps,list) or not (1<=len(steps)<=300):raise ValueError('Use 1..300 steps')
    shots=set()
    for step in steps:
        if not isinstance(step,dict) or len(step)!=1: raise ValueError('Each step is one JSON key')
        op,v=next(iter(step.items()))
        if op=='wait_ms':
            if type(v)!=int or not 0<=v<=15000:raise ValueError('wait_ms outside 0..15000')
        elif op=='text':
            if not isinstance(v,list) or len(v)!=2 or not all(isinstance(s,str) and s.strip() for s in v):raise ValueError('text needs [selector,substring]')
        elif op in ('click','tap','visible','hidden','enabled','key','shot','sample'):
            if not isinstance(v,str) or not v.strip() or len(v)>400:raise ValueError('Empty or very long step')
            if op in ('shot','sample'):
                if not v.isascii() or not v.replace('-','').replace('_','').isalnum() or len(v)>48 or v.lower() in shots:raise ValueError('Use unique short ASCII names for samples and shots')
                shots.add(v.lower())
        else:raise ValueError('Unknown action '+op)
    return steps

def stats(series):
    values=sorted(series)
    def p(k):return round(values[math.ceil(k*len(values))-1],3)
    return dict(intervals=len(values),elapsed_ms=round(sum(values),3),
        p50_ms=p(.50),p95_ms=p(.95),p99_ms=p(.99),max_ms=round(max(values),3),
        over_100ms=sum(v>100 for v in values),callbacks_s=round(1000*len(values)/sum(values),3))

def sample(page,sec,warm):
    # Use the document clock, without calling any game internals.
    if warm:page.wait_for_timeout(warm*1000)
    vals=page.evaluate("""ms=>new Promise((resolve,reject)=>{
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
    })""",sec*1000)
    if not vals or sum(vals)<sec*1000-1: raise ValueError('Missing measurement window')
    return vals

def run(play,args,plan,out,iteration):
    folder=out/('run-%02d'%iteration)
    folder.mkdir()
    browser=None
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
                loc=p.locator('css='+(v[0] if op=='text' else v))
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
                    elif op=='text':
                        wait.to_be_visible(timeout=args.timeout)
                        wait.to_contain_text(v[1],timeout=args.timeout)
                    info['assertions']+=1
            row.update(passed=True,elapsed_ms=round((time.perf_counter()-start)*1000,2))
        p.wait_for_timeout(180)
        info['passed']=not issues
    except Exception as e:
        issue(type(e).__name__,str(e).replace(str(args.html.resolve()),'<game>'))
    finally:
        if browser:browser.close()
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
    plan=validate_plan(json.loads(a.plan.read_text(encoding='utf-8-sig')) if a.plan else [{'wait_ms':600},{'shot':'home'}])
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
