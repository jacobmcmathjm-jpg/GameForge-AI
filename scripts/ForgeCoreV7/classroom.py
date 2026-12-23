"""Room planning and walkable-space checks for the Night Register V6 fixture."""
import json,math,struct,re
from collections import deque
from pathlib import Path

def prompt(text):
    m=re.fullmatch(r'(?:create (?:a )?)?(?:(day|night) )?(?:history )?classroom (?:with |for )?(8|10|12)(?: seats| students)?[.]?', ' '.join(text.lower().split()))
    if not m:
        raise ValueError('Try "Create a night history classroom with 10 seats". Supported counts are 8, 10 and 12.')
    return m[1] or 'day',int(m[2])

def check(items,seats):
    boxes=[]
    sizes={'PupilDesk':(.53,.75),'BentwoodChair':(.48,.48),'FacultyDesk':(.78,1.66),'Sideboard':(1.68,.80),'Stacks0':(.42,1.56)}
    for o in items:
        name=o['name']
        if name not in sizes:continue
        x,y,z=o['translation']
        w,d=sizes[name]
        if not (w/2+.09<x<7.91-w/2 and d/2+.09<z<7.91-d/2 and abs(y)<.01):
            raise ValueError('Outside floor or floating: '+name)
        for a,b,c,e,_ in boxes:
            if abs(x-a)<(w+c)*.5-.001 and abs(z-b)<(d+e)*.5-.001:
                raise ValueError('Overlapping furniture: '+name)
        boxes.append((x,z,w,d,name))
    for role in ['PupilDesk','BentwoodChair']:
        if sum(b[-1]==role for b in boxes)!=seats:raise ValueError('Missing '+role)
    def free(i,j):
        return 4<=i<=76 and 4<=j<=76 and all(abs(i/10-x)>w/2+.25 or abs(j/10-z)>d/2+.25 for x,z,w,d,_ in boxes)
    start=(40,76)
    if not free(*start):raise ValueError('Exit blocked')
    q=deque([start]);reach={start}
    while q:
        x,z=q.popleft()
        for n in [(x+1,z),(x-1,z),(x,z+1),(x,z-1)]:
            if n not in reach and free(*n):reach.add(n);q.append(n)
    for x,z,w,d,name in boxes:
        if name in ('FacultyDesk','BentwoodChair') and not any(math.hypot(i/10-x,j/10-z)<.97 for i,j in reach):
            raise ValueError('No access to '+name)
    if (66,68) not in reach:raise ValueError('Viewpoint obstructed')
    return len(reach)

def plan(project,folder,brief):
    light,seats=prompt(brief)
    data=(project/'Sources/Bellwether.glb').read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:20+n])
    templates={}
    items=[]
    for node in g['nodes']:
        if 'mesh' not in node:continue
        x,y,z=node['translation']
        name=node['name']
        if not (-.001<=x<=8.001 and -.001<=z<=8.001):continue
        if name in ('PupilDesk','BentwoodChair','Textbooks'):
            templates.setdefault(name,node)
            if name!='Textbooks' or x>2:continue
        items.append(node)
    anchors=[]
    for row,count in enumerate({8:[3,2,3],10:[3,4,3],12:[4,4,4]}[seats]):
        x=[2.47,4.42,6.27][row]
        for col,z in enumerate({2:[2.34,5.36],3:[1.62,3.67,5.72],4:[1.62,2.95,4.54,5.87]}[count]):
            for role,dx in [('PupilDesk',0),('BentwoodChair',.56)]:
                items.append(dict(templates[role],translation=[x+dx,0,z]))
            if (row+col)%3==0:
                items.append(dict(templates['Textbooks'],translation=[x,.741,z]))
            else:anchors.append([x,z])
    cells=check(items,seats)
    if sum(o['name']=='Doorway' for o in items)!=1 or sum(o['name']=='Wall8' for o in items)!=3:
        raise ValueError('Unexpected room shell')
    g['nodes']=items
    g['scenes']=[{'nodes':list(range(len(items)))}]
    g['scene']=0
    header=json.dumps(g,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    tail=data[20+n:]
    (folder/'shell.glb').write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(header)+len(tail),len(header),0x4e4f534a)+header+tail)
    (folder/'plan.json').write_text(json.dumps(dict(light=light,seats=seats,reachableCells=cells,
        books=anchors,placements=items),indent=2))
