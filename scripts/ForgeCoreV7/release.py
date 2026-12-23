"""Local human review. Only the reviewed zip is a release, never a working directory."""
import argparse,datetime,json,math,zipfile,shutil,tempfile,sys
from pathlib import Path
import quality
from quality import require,Reject
from trial import digest,write
import engine

LIMITS={'geometry':90,'textures':90,'materials':90,'visualRealism':90,'placement':95}

def inspect(folder):
    require(not (folder/'rejected.json').exists(),'Rejected generation attempt')
    report=json.loads((folder/'quality.json').read_bytes())
    actual=quality.inspect(folder,engine.validate(folder))
    candidate=quality.fingerprint(folder)
    require((folder/'Unity/Assets/RoomSource/Candidate.txt').read_text()==candidate,'Changed files. Rebuild and review.')
    require(report==dict(actual,candidate=candidate),'Report no longer matches the room')
    return candidate

def performance(data,candidate):
    require(data.get('candidate')==candidate,'Wrong candidate in frame log')
    require(data.get('width')==1920 and data.get('height')==1080,'Expected 1080p')
    require('RTX 3070' in data.get('device','') and not any(x in data['device'].lower() for x in ('ti','laptop')),'Desktop RTX 3070 evidence required')
    require(bool(data.get('build')) and bool(data.get('utc')),'Missing build ID or sample time')
    frames=data.get('milliseconds',[])
    require(len(frames)==600 and all(type(f) in (float,int) and math.isfinite(f) and f>0 for f in frames),'Invalid frame samples')
    fps=600000/sum(frames)
    p95=sorted(frames)[569]
    require(fps>=60 and p95<=18 and max(frames)<=50,'Hardware budget missed')
    return dict(fps=round(fps,2),p95ms=p95,maxMs=max(frames),device=data['device'],memoryMB=data.get('memoryMB'))

def human(form,candidate):
    require(form.get('candidate')==candidate,'Review is for a different version')
    for key in ['reviewer','licenceEvidence','visualNotes','build']:
        require(isinstance(form.get(key),str) and form[key].strip(),'Fill in '+key)
    for key in ['allViewsInspected','unityInspected','rightsConfirmed','noVisibleDefects','approve']:
        require(form.get(key) is True,'Pending '+key)
    values=[]
    for key,minimum in LIMITS.items():
        score=form['scores'].get(key)
        require(type(score)==int and minimum<=score<=100,key+' score below threshold or missing')
        values.append(score)
    require(sum(values)>=92*len(values),'Mean score below 92')
    return sum(values)/len(values)

def template(folder,destination):
    candidate=inspect(folder)
    with destination.open('x',encoding='utf8') as f:
        json.dump(dict(candidate=candidate,reviewer='',visualNotes='',licenceEvidence='',build='',
            allViewsInspected=False,unityInspected=False,noVisibleDefects=False,
            rightsConfirmed=False,approve=False,scores={k:None for k in LIMITS}),f,indent=2)

def export(folder,formpath,logpath,out):
    candidate=inspect(folder)
    form=json.loads(formpath.read_bytes())
    log=json.loads(logpath.read_bytes())
    score=human(form,candidate)
    metrics=performance(log,candidate)
    require(log['build']==form['build'],'Review and measurement build IDs differ')
    require(not out.exists(),'Use a new filename')
    receipt=dict(candidate=candidate,visualMean=score,performance=metrics,
        recorded=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='static classroom',
        decision='local reviewer approval',policy=digest(quality.BASE))
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        snapshot=Path(tmp)/'room'
        snapshot.mkdir()
        for name in ['Classroom.glb','plan.json','render.json','quality.json',*quality.SHOTS]:
            shutil.copyfile(folder/name,snapshot/name)
        shutil.copytree(folder/'Unity',snapshot/'Unity')
        require(inspect(snapshot)==candidate,'Files changed during export')
        with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(snapshot.rglob('*')):
                if f.is_file():z.write(f,f.relative_to(snapshot))
            for key,obj in [('receipt',receipt),('review',form),('measurement',log)]:
                z.writestr(key+'.json',json.dumps(obj,indent=2))
    return receipt

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--template',type=Path)
    group.add_argument('--export',type=Path,nargs=3,metavar=('REVIEW','FRAME_LOG','NEW_ZIP'))
    args=parser.parse_args()
    if args.template:template(args.folder,args.template)
    elif args.export:print(export(args.folder,*args.export))
    else:print('Technical pass only. Held for review.',inspect(args.folder))
