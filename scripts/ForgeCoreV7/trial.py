"""Local V7 trial. Only built-in jobs. Never execute code from a Unity project."""
import argparse, contextlib, hashlib, json, os, shutil, struct, subprocess, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECIPE = HERE / 'bell.py'
JOBS = ('audit','make','preview','catalogue')
OUTPUTS = {'audit':['school.json'], 'make':['Bell.blend','Bell.glb'],
           'preview':['Bell.png','device.json'], 'catalogue':['catalogue.json']}

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def write(p,data):
    with tempfile.NamedTemporaryFile(mode='w',dir=p.parent,delete=False,encoding='utf8') as f:
        json.dump(data,f,indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,p)

@contextlib.contextmanager
def lock(folder):
    with (folder/'run.lock').open('a+b') as f:
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def inspect_glb(path):
    with path.open('rb') as f:
        magic,version,size,length,kind=struct.unpack('<4sIIII',f.read(20))
        if (magic,version,size,kind)!=(b'glTF',2,path.stat().st_size,0x4e4f534a) or length>16000000:
            raise ValueError('Invalid GLB header')
        data=json.loads(f.read(length))
    if any('uri' in a for a in data['buffers']+data.get('images',[])):
        raise ValueError('External asset dependency')
    total=0
    for n in data['nodes']:
        if 'mesh' in n:
            for part in data['meshes'][n['mesh']]['primitives']:
                if part.get('mode',4)!=4:
                    raise ValueError('Expected triangle mode')
                count=data['accessors'][part['indices']]['count']
                if count%3:
                    raise ValueError('Partial triangle')
                total+=count//3
    if not total:
        raise ValueError('Empty asset')
    return dict(instancedTriangles=total,clips=[a.get('name') for a in data.get('animations',[])])

def inventory(root):
    rel=['Sources/Bellwether.glb','Sources/Monitor/Monitor.glb','Assets/Resources/Story.json',
         'Assets/Resources/Routes.bytes','Assets/Resources/Dressing.json']
    rel.extend('Assets/Resources/PBR/'+k+'_'+t+'.bytes' for k in
               ('wood_table_001','concrete_floor_02','plastered_wall_02') for t in ('Diffuse','nor_gl','Rough'))
    out={}
    for name in rel:
        p=(root/name).resolve(strict=True)
        if not p.is_relative_to(root) or not p.is_file() or not p.stat().st_size:
            raise ValueError(name)
        out[name]=digest(p)
    return out

def audit(project,inputs):
    story=json.loads((project/'Assets/Resources/Story.json').read_bytes())
    actor=inspect_glb(project/'Sources/Monitor/Monitor.glb')
    if len(story['rooms'])!=23 or len(story['missions'])!=3 or 'Search' not in actor['clips']:
        raise ValueError('Expected Night Register V6 room, mission and animation structure')
    if (project/'Assets/Resources/Routes.bytes').stat().st_size!=361*201:
        raise ValueError('Route grid mismatch')
    return dict(rooms=23,missions=3,actor=actor,school=inspect_glb(project/'Sources/Bellwether.glb'),inputs=inputs)

def blender(exe,folder,mode):
    with (folder/(mode+'.log')).open('wb') as log:
        subprocess.run([str(exe),'-b','--factory-startup','--disable-autoexec','-t','6',
                        '--python-exit-code','1','-P',str(RECIPE),'--',mode],
                       cwd=folder,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1800)

def run(project,out,exe,mode,stop):
    project=project.resolve(strict=True)
    out=out.resolve()
    if out.is_relative_to(project) or project.is_relative_to(out):
        raise ValueError('Use a separate work folder')
    out.mkdir(parents=True,exist_ok=True)
    with lock(out):
        path=out/'state.json'
        if not path.exists() and any(p.name!='run.lock' for p in out.iterdir()):
            raise ValueError('Start in an empty dedicated work directory')
        state=json.loads(path.read_bytes()) if path.exists() else {}
        if state and state.get('format')!='ForgeCoreV7-1':
            raise ValueError('Unrecognised checkpoint')
        inputs=inventory(project)
        config=dict(inputs=inputs,runner=digest(Path(__file__)),recipe=digest(RECIPE),device=mode,blender=digest(exe))
        if state.get('config')!=config:
            state={'format':'ForgeCoreV7-1','config':config,'done':{}}
        done=state['done']
        for i,job in enumerate(JOBS):
            files=OUTPUTS[job]
            record=done.get(job,{})
            if all((out/name).is_file() and digest(out/name)==record.get('files',{}).get(name) for name in files):
                print('Verified',job)
            else:
                for stale in JOBS[i:]:
                    done.pop(stale,None)
                stage=Path(tempfile.mkdtemp(prefix=job+'-',dir=out))
                state['active']=job
                state['attempt']=stage.name
                state.pop('error',None)
                write(path,state)
                if (out/'catalogue.json').exists():
                    os.replace(out/'catalogue.json',stage/'previous-catalogue.json')
                start=time.monotonic()
                print('Starting',job,flush=True)
                try:
                    if job=='audit':
                        write(stage/files[0],audit(project,inputs))
                    elif job=='make':
                        blender(exe,stage,'make')
                        inspect_glb(stage/'Bell.glb')
                    elif job=='preview':
                        shutil.copyfile(out/'Bell.glb',stage/'Bell.glb')
                        try:
                            blender(exe,stage,mode)
                        except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                            if mode!='auto':
                                raise
                            blender(exe,stage,'cpu')
                            info=json.loads((stage/'device.json').read_bytes())
                            info['retry']='auto failed, see auto.log'
                            write(stage/'device.json',info)
                        if (stage/'Bell.png').read_bytes()[:8]!=bytes.fromhex('89504e470d0a1a0a'):
                            raise ValueError('Preview missing')
                    else:
                        if inventory(project)!=inputs:
                            raise ValueError('Project changed during run')
                        write(stage/files[0],dict(id='bellwether-bell-01',role='wall bell',
                            widthDepthHeightMetres=json.loads((out/'device.json').read_bytes())['dimensionsWidthDepthHeight'],pivot='bottom of back plate on wall plane, centred on plate',
                            review={'visual':'pending','rights':'pending'},placement='none',
                            source=digest(RECIPE),files={k:v for j in ('make','preview') for k,v in done[j]['files'].items()},
                            geometry=inspect_glb(out/'Bell.glb')))
                    hashes={name:digest(stage/name) for name in files}
                    for name in files:
                        os.replace(stage/name,out/name)
                    done[job]=dict(files=hashes,seconds=round(time.monotonic()-start,3))
                    state['active']=None
                    write(path,state)
                except BaseException as e:
                    state['error']=repr(e)
                    write(path,state)
                    raise
            if job==stop:
                break
        print('Checkpoint:',path)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('project',type=Path)
    cli.add_argument('work',type=Path)
    cli.add_argument('--blender',default=shutil.which('blender'))
    cli.add_argument('--device',choices=['cpu','auto'],default='auto')
    cli.add_argument('--stop-after',choices=JOBS)
    args=cli.parse_args()
    if not args.blender:
        cli.error('Supply --blender with your installed Blender executable')
    run(args.project,args.work,Path(args.blender).resolve(strict=True),args.device,args.stop_after)
