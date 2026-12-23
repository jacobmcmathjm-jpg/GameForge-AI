"""Serial classroom queue. Local jobs only, fixed worker, no project scripts executed."""
import argparse,contextlib,datetime,os,json,shutil,subprocess,time,sys,struct,tempfile,math
from pathlib import Path
from trial import digest,inventory,inspect_glb,lock,write,run
from classroom import plan,prompt
import quality
try:
    import psutil
except ImportError:
    psutil=None
HERE=Path(__file__).resolve().parent

def resources():
    data={}
    if psutil:
        data.update(cpu=psutil.cpu_percent(),availableMB=psutil.virtual_memory().available//1048576)
    elif os.name=='nt':
        import ctypes as c
        mem=(c.c_uint64*8)()
        mem[0]=64
        if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(mem)):
            data['availableMB']=mem[2]//1048576
        clock=[c.c_uint64() for _ in range(3)]
        if c.windll.kernel32.GetSystemTimes(*(c.byref(x) for x in clock)):
            i,k,u=[x.value for x in clock]
            last=getattr(resources,'last',(i,k+u))
            if k+u>last[1]:data['cpu']=round(100*(1-(i-last[0])/(k+u-last[1])),1)
            resources.last=(i,k+u)
    elif Path('/proc/meminfo').exists():
        data['availableMB']=int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])//1024
    tool=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/nvidia-smi.exe' if os.name=='nt' else Path('/usr/bin/nvidia-smi')
    if tool.is_file():
        try:
            s=subprocess.check_output([str(tool),'--query-gpu=memory.free,memory.total,utilization.gpu','--format=csv,noheader,nounits'],timeout=4,text=True,stderr=subprocess.DEVNULL)
            rows=[[int(v) for v in row.split(',')] for row in s.strip().splitlines()]
            data.update(freeVRAM=min(row[0] for row in rows),gpu=rows[0][2],totalVRAM=rows[0][1])
        except (ValueError,IndexError,subprocess.SubprocessError,OSError):pass
    return data

def policy(data,device):
    if data.get('availableMB',99999)<2048:return 'wait'
    return 'cpu' if data.get('freeVRAM',99999)<3072 else device

def report(root,stage,**extra):
    data=resources()
    stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    row=dict(stage=stage,time=stamp,**data,**extra)
    write(root/'status.json',row)
    with (root/'events.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(row)+'\n')
    print(stamp[11:19],stage,extra,'CPU',data.get('cpu','?'),'RAM free MB',data.get('availableMB','?'),'GPU',data.get('gpu','?'),'VRAM free MB',data.get('freeVRAM','?'),flush=True)
    return data

def wait_ready(root,device):
    for _ in range(61):
        chosen=policy(report(root,'preflight'),device)
        if chosen!='wait':return chosen
        time.sleep(5)
    raise RuntimeError('Under 2 GiB available RAM. Resume later.')

def validate(folder):
    project=folder/'Unity/Assets/RoomSource'
    info=json.loads((folder/'render.json').read_bytes())
    meta=json.loads((project/'Materials.json').read_bytes())['items']
    for m in meta:
        if m['key'] and not (project/(m['key']+'_Diffuse.bytes')).is_file():raise ValueError('Missing texture')
    total=0
    with (project/'Room.bytes').open('rb') as f:
        def integer():return struct.unpack('<i',f.read(4))[0]
        objects=integer()
        if not 1<=objects<=5000 or objects!=info['objects'] or len(meta)!=info['materials']:raise ValueError('Manifest mismatch')
        for _ in range(objects):
            size=integer()
            if not 0<size<=512:raise ValueError('Name')
            f.read(size).decode()
            count=integer()
            if not 0<count<=1000000:raise ValueError('Vertex count')
            data=f.read(count*32)
            if len(data)!=count*32 or not all(math.isfinite(x[0]) for x in struct.iter_unpack('<f',data)):raise ValueError('Invalid vertex')
            groups=integer()
            if not 0<groups<=512:raise ValueError('Groups')
            for _ in range(groups):
                if not 0<=integer()<len(meta):raise ValueError('Material index')
                n=integer()
                if not 0<n<=3000000 or n%3:raise ValueError('Index count')
                faces=f.read(n*4)
                if len(faces)!=n*4 or any(not 0<=x[0]<count for x in struct.iter_unpack('<i',faces)):raise ValueError('Triangle index')
                total+=n//3
        if f.read():raise ValueError('Trailing bytes')
    glb=inspect_glb(folder/'Classroom.glb')
    if glb['instancedTriangles']!=total:raise ValueError(('Triangle counts disagree',total,glb))
    png=(folder/'Classroom.png').read_bytes()
    if not png.startswith(bytes.fromhex('89504e470d0a1a0a')) or b'IEND' not in png[-16:]:raise ValueError('Incomplete preview')
    return dict(**info,triangles=total,visualReview='pending',rightsReview='pending',unity='untested')

def bundle(folder):
    editor=folder/'Unity/Assets/Editor'
    editor.mkdir(exist_ok=True)
    shutil.copyfile(HERE/'BuildRoom.cs',editor/'BuildRoom.cs')
    unity=folder/'Unity'
    for key in ('Packages','ProjectSettings'):(unity/key).mkdir(exist_ok=True)
    (unity/'Packages/manifest.json').write_text(json.dumps({'dependencies':{'com.unity.modules.'+k:'1.0.0' for k in ['audio','imageconversion','jsonserialize']}}))
    (unity/'ProjectSettings/ProjectVersion.txt').write_text('m_EditorVersion: 6000.5.5f1\n')
    (unity/'Assets/RoomSource/Lighting.txt').write_text(json.loads((folder/'plan.json').read_bytes())['light'])
    shutil.copyfile(HERE/'FrameEvidence.cs',unity/'Assets/FrameEvidence.cs')
    result=quality.inspect(folder,validate(folder))
    result['candidate']=quality.fingerprint(folder)
    (unity/'Assets/RoomSource/Candidate.txt').write_text(result['candidate'])
    write(folder/'quality.json',result)

def launch(root,folder,exe,project,device):
    args=[str(exe),'-b','--factory-startup','--disable-autoexec','-t','6','--python-exit-code','1','-P',str(HERE/'furnish.py'),'--',str(project),device]
    with (folder/'blender.log').open('wb') as log:
        proc=subprocess.Popen(args,cwd=folder,stdout=log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+1800
        try:
            while proc.poll() is None:
                report(root,'render',job=folder.name,device=device)
                if time.monotonic()>deadline:raise TimeoutError('Blender exceeded 30 minutes')
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:pass
            if proc.returncode:raise RuntimeError('Blender exit '+str(proc.returncode))
        finally:
            if proc.poll() is None:proc.kill();proc.wait()

def hashes(folder):
    return {p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='blender.log'}

def queue(project,root,exe,briefs,device='auto'):
    root=root.resolve();project=project.resolve(strict=True);exe=exe.resolve(strict=True)
    if root.is_relative_to(project) or project.is_relative_to(root):raise ValueError('Separate work directory required')
    for text in briefs:prompt(text)
    root.mkdir(parents=True,exist_ok=True)
    with lock(root):
        q=root/'queue.json'
        if not q.exists() and any(f.name!='run.lock' for f in root.iterdir()):raise FileExistsError('Use an empty work folder')
        if not q.exists() and not briefs:raise ValueError('Provide a classroom prompt for a new queue')
        if q.exists():
            prev=json.loads(q.read_bytes())
            if prev.get('format')!=71:raise ValueError('Unknown queue')
            if prev['project']!=str(project):raise ValueError('Project changed')
            if not briefs:briefs=prev['briefs']
            if briefs!=prev['briefs']:raise ValueError('Use a new output folder for a different queue')
        for text in briefs:prompt(text)
        write(q,dict(format=71,project=str(project),briefs=briefs))
        try:
            config=dict(inputs=inventory(project),scripts={name:digest(HERE/name) for name in ['engine.py','trial.py','bell.py','furnish.py','classroom.py','BuildRoom.cs','FrameEvidence.cs','quality.py','standard.json','release.py']},blender=digest(exe),device=device)
            selected=wait_ready(root,device)
            report(root,'bell')
            run(project,root/'bell',exe,selected,None)
            config['bell']=digest(root/'bell/Bell.glb')
            for i,text in enumerate(briefs):
                record=root/('job-%03d.json'%i)
                if record.exists():
                    old=json.loads(record.read_bytes())
                    candidate=(root/old['folder']).resolve()
                    if candidate.parent!=root:raise ValueError('Unexpected output location')
                    if old['config']==config and old['brief']==text and old['files'] and old['files']==hashes(candidate):
                        report(root,'verified',job=i);continue
                for attempt in range(3):
                    selection=wait_ready(root,device if attempt==0 else 'cpu')
                    folder=Path(tempfile.mkdtemp(prefix='room-%03d-'%i,dir=root))
                    report(root,'planning',job=i,brief=text,attempt=attempt+1,folder=folder.name)
                    plan(project,folder,text)
                    shutil.copyfile(root/'bell/Bell.glb',folder/'Bell.glb')
                    try:
                        launch(root,folder,exe,project,selection)
                        bundle(folder)
                        if inventory(project)!=config['inputs']:raise ValueError('Inputs changed during assembly')
                        write(record,dict(config=config,folder=folder.name,brief=text,files=hashes(folder)))
                        report(root,'awaiting-review',job=i,folder=folder.name)
                        break
                    except (ValueError,RuntimeError,TimeoutError,OSError,struct.error) as e:
                        report(root,'attempt-failed',job=i,error=str(e))
                        write(folder/'rejected.json',dict(reason=str(e),attempt=attempt+1,release='blocked'))
                        if attempt==2:raise
            report(root,'complete',jobs=len(briefs),release='held for review')
        except BaseException as e:
            report(root,'stopped',error=repr(e));raise

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('project',type=Path);parser.add_argument('work',type=Path)
    parser.add_argument('--blender',default=shutil.which('blender'))
    parser.add_argument('--device',choices=['auto','cpu'],default='auto')
    parser.add_argument('--room',action='append',default=[])
    args=parser.parse_args()
    if not args.blender:parser.error('Provide --blender')
    queue(args.project,args.work,Path(args.blender),args.room,args.device)
