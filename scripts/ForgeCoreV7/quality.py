"""Production checks for the bounded V7 History classroom recipe."""
from pathlib import Path
import hashlib,json,math,struct
from PIL import Image, ImageStat
from trial import digest,write
from classroom import check,plan

HERE=Path(__file__).resolve().parent
BASE=HERE/'standard.json'
SHOTS=('Classroom.png','Desks.png','Exit.png')
BINDINGS={'Terrazzo':'concrete_floor_02','Jade':'plastered_wall_02','Lime':'plastered_wall_02',
          'Honey':'wood_table_001','Walnut':'wood_table_001'}

class Reject(ValueError):pass

def require(condition,reason):
    if not condition:raise Reject(reason)

def pixels(path):
    with Image.open(path) as im:
        require(im.format=='PNG' and im.size==(1024,680),'Preview resolution or format: '+path.name)
        im.verify()
    with Image.open(path) as im:
        require(im.convert('RGBA').getchannel('A').getextrema()==(255,255),'Transparent preview')
        lum=im.convert('L')
        hist=lum.histogram()
        stats=ImageStat.Stat(lum)
        return dict(mean=round(stats.mean[0],2),contrast=round(stats.stddev[0],2),
                    black=round(sum(hist[:4])/sum(hist),4),white=round(sum(hist[-4:])/sum(hist),4),
                    grid=list(lum.resize((16,10),Image.Resampling.BOX).getdata()))

def images(folder,light,baseline):
    shots={}
    for name in SHOTS:
        row=pixels(folder/name)
        require(8<row['mean']<238 and row['contrast']>=9 and max(row['black'],row['white'])<.7,
                'Exposure or contrast outside guardrails: '+name)
        require(all(row['grid']!=other['grid'] for other in shots.values()),'Repeated viewpoint')
        shots[name]=row
    primary=shots['Classroom.png']
    ref=baseline['lighting'][light]
    deviation=sum(abs(a-b) for a,b in zip(primary['grid'],ref['grid']))/160
    require(.60<=primary['mean']/ref['mean']<=1.45 and primary['contrast']>=.62*ref['contrast']
            and deviation<=32,'Main view outside reference luminance limits')
    for row in shots.values():del row['grid']
    return dict(views=shots,meanGridDifference=round(deviation,2),comparison=ref['label'])

def texture_checks(src,standard):
    materials=json.loads((src/'Materials.json').read_bytes())['items']
    labels={m['label']:m['key'] for m in materials}
    require(len(labels)==len(materials),'Duplicate material label')
    for label,key in BINDINGS.items():require(labels.get(label)==key,'Incorrect surface: '+label)
    expected=standard['textures']
    for name,sha in expected.items():
        p=src/name
        require(p.is_file(),'Missing map: '+name)
        with Image.open(p) as im:
            require(im.size==(2048,2048),'2K map required: '+name)
            im.load()
        require(digest(p)==sha,'Changed reference map: '+name)
    for m in materials:
        require(all(math.isfinite(x) and 0<=x<=1 for x in [*m['rgb'],m['metal'],m['rough']]),'Invalid material value')
        if m['key']:
            key=m['key']
            require(key.isascii() and key.replace('_','').isalnum(),'Invalid key')
            with Image.open(src/(key+'_Diffuse.bytes')) as im:im.verify()
    return len(expected)

def geometry(src,layout):
    # World-space vertices allow a cross-check of exported desks against the floor plan.
    from collections import defaultdict
    positions=defaultdict(list)
    with (src/'Room.bytes').open('rb') as f:
        def num():return struct.unpack('<i',f.read(4))[0]
        objects=num()
        for _ in range(objects):
            name=f.read(num()).decode().split('.')[0]
            count=num()
            vertices=f.read(32*count)
            if name in ('PupilDesk','BentwoodChair','FacultyDesk'):
                rows=list(struct.iter_unpack('<8f',vertices))
                bounds=[(min(r[k] for r in rows),max(r[k] for r in rows)) for k in range(3)]
                require(abs(bounds[1][0])<.025 and .70<bounds[1][1]<1.05,'Grounding or height: '+name)
                positions[name].append((sum(bounds[0])/2,sum(bounds[2])/2))
            for _ in range(num()):
                num();f.seek(num()*4,1)
    for role in ('PupilDesk','BentwoodChair','FacultyDesk'):
        expected=[o['translation'] for o in layout['placements'] if o['name']==role]
        actual=positions[role]
        require(len(expected)==len(actual),'Export count: '+role)
        for x,_,z in expected:
            nearest=min(actual,key=lambda p:math.dist(p,(x,z)))
            require(math.dist(nearest,(x,z))<.075,'Export location: '+role)
            actual.remove(nearest)
    return objects

def inspect(folder,technical):
    spec=json.loads(BASE.read_bytes())
    src=folder/'Unity/Assets/RoomSource'
    layout=json.loads((folder/'plan.json').read_bytes())
    require(layout['seats'] in (8,10,12) and layout['light'] in ('day','night'),'Unknown room profile')
    cells=check(layout['placements'],layout['seats'])
    require(cells==layout['reachableCells'],'Reachability drift')
    require(geometry(src,layout)==technical['objects'],'Geometry count')
    require(45000<=technical['triangles']<=90000,'Outside provisional classroom triangle budget')
    maps=texture_checks(src,spec)
    metrics=images(folder,layout['light'],spec)
    return {
            **technical,'profile':'Production / History 101','technical':'pass','release':'held',
            'performance':'pending','maps2K':maps,'standard':digest(BASE),'reachableCells':cells,**metrics}

def fingerprint(folder):
    paths=['Classroom.glb','plan.json','render.json',*SHOTS]
    for p in (folder/'Unity').rglob('*'):
        if p.is_file() and p.name!='Candidate.txt':paths.append(p.relative_to(folder).as_posix())
    records={name:digest(folder/name) for name in sorted(paths)}
    records['policy']=digest(BASE)
    records['checker']=digest(HERE/'quality.py')
    return hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest()
