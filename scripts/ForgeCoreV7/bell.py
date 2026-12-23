"""Bounded, original school bell recipe. Run through trial.py with Blender 4.3."""
import bpy as B, os, sys, math, json
from mathutils import Vector
from math import pi, sin, cos
op=B.ops
op.wm.read_factory_settings(use_empty=True)
scene=B.context.scene
mode=sys.argv[-1]
def paint(name,hexcode,metal,rough):
    m=B.data.materials.new(name)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=tuple((i/255)**2.2 for i in bytes.fromhex(hexcode))+(1,)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=rough
    return m
if mode=='make':
    red=paint('Oxblood enamel','942622',.48,.33)
    edge=paint('Worn lip','b24c32',.61,.36)
    iron=paint('Cast body','272c2c',.78,.44)
    brass=paint('Brushed brass','bc9051',.77,.36)
    steel=paint('Steel','82807a',.9,.32)
    ink=paint('Ink','231e1b',.06,.61)
    def finish(name,m,b=0):
        o=B.context.object
        o.name=name
        o.data.materials.append(m)
        if b:
            mod=o.modifiers.new('Edge radius','BEVEL')
            mod.width=b
            mod.segments=3
            o.modifiers.new('Workshop normals','WEIGHTED_NORMAL')
        return o
    def box(name,pos,size,m,b=.001):
        op.mesh.primitive_cube_add(size=1,location=pos)
        B.context.object.dimensions=size
        op.object.transform_apply(location=False,rotation=False,scale=True)
        return finish(name,m,b)
    def cap(name,x,y,z,r,h,m,n=32):
        op.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=(x,y,z),rotation=(pi/2,0,0))
        return finish(name,m,min(.0008,h*.2))
    def screw(x,y,z):
        cap('Screw',x,y,z,.0037,.002,steel,16)
        slot=box('Slot',(x,y-.0011,z),(.0055,.0004,.00085),ink,.0001)
        slot.rotation_euler.y=x*42+z*20
    box('Back plate',(0,-.004,.133),(.156,.008,.266),iron,.003)
    box('Relay housing',(0,-.029,.124),(.125,.048,.224),red,.008)
    for x in [-.067,.067]:
        for z in [.012,.254]:
            screw(x,-.009,z)
    for x in [-.061,.061]:
        for z in [.038,.046,.054,.062,.07]:
            box('Vent',(x,-.031,z),(.004,.026,.003),iron)
    box('Serial plate',(0,-.054,.04),(.097,.003,.042),brass)
    for x in [-.043,.043]:
        screw(x,-.056,.04)
    for label,z,size in [('B E L L W E T H E R',.05,.008),('CLASS CHANGE',.039,.009),('24 V    /    B - 017',.028,.006)]:
        op.object.text_add(location=(0,-.0557,z),rotation=(pi/2,0,0))
        t=B.context.object.data
        t.body=label
        t.align_x=t.align_y='CENTER'
        t.size=size
        t.extrude=.00008
        t.resolution_u=3
        finish('Stamp',ink)
        op.object.convert(target='MESH')
    # Hollow spun shell in metres, looking down the wall normal.
    rings=[(.006,.113),(.025,.112),(.048,.108),(.066,.101),(.079,.091),(.087,.079),(.09,.068),(.09,.061),(.089,.059),(.086,.059),(.085,.061),(.085,.069),(.081,.08),(.072,.091),(.057,.098),(.032,.105),(.006,.108)]
    verts=[]; faces=[]
    for r,d in rings:
        for i in range(96):
            a=2*pi*i/96
            verts.append((r*cos(a),-d,.165+r*sin(a)))
    for j in range(len(rings)-1):
        for i in range(96):
            k=96*j+i
            l=96*j+(i+1)%96
            faces.append((k,k+96,l+96,l))
    mesh=B.data.meshes.new('Pressed metal')
    mesh.from_pydata(verts,[],faces)
    o=B.data.objects.new('Gong',mesh)
    scene.collection.objects.link(o)
    mesh.materials.append(red);mesh.materials.append(edge)
    for p in mesh.polygons:
        p.use_smooth=True
        p.material_index=int(p.index//96 in (7,8))
    cap('Hub',0,-.084,.165,.009,.062,iron)
    cap('Washer',0,-.114,.165,.017,.003,brass,64)
    cap('Hex',0,-.119,.165,.009,.009,steel,6)
    cap('Thread',0,-.125,.165,.005,.004,iron)
    box('Striker arm',(.079,-.043,.094),(.06,.008,.009),steel).rotation_euler.y=-.63
    cap('Hammer',.099,-.056,.109,.011,.045,brass)
    op.wm.save_as_mainfile(filepath=os.path.abspath('Bell.blend'))
    op.export_scene.gltf(filepath=os.path.abspath('Bell.glb'),export_format='GLB',export_apply=True)
else:
    op.import_scene.gltf(filepath=os.path.abspath('Bell.glb'))
    B.context.view_layer.update()
    corners=[o.matrix_world @ Vector(c) for o in scene.objects if o.type=='MESH' for c in o.bound_box]
    dims=[round(max(c[i] for c in corners)-min(c[i] for c in corners),6) for i in range(3)]
    scene.render.engine='CYCLES'
    scene.cycles.samples=24
    scene.cycles.use_denoising=False
    scene.render.resolution_x=800
    scene.render.resolution_y=900
    scene.render.resolution_percentage=100
    scene.world=B.data.worlds.new('Studio')
    scene.world.color=(.06,.07,.08)
    op.mesh.primitive_cube_add(size=1,location=(0,.006,.13))
    B.context.object.dimensions=(2,.012,2)
    B.context.object.data.materials.append(paint('Studio wall','324748',.04,.82))
    def aim(o):
        o.rotation_euler=(Vector((0,-.04,.133))-o.location).to_track_quat('-Z','Y').to_euler()
    for pos,energy,size,col in [((-.34,-.35,.49),5,.31,(1,.84,.7)),((.28,-.18,.22),2,.19,(.66,.85,1)),((0,-.42,.02),.7,.22,(1,.87,.7))]:
        op.object.light_add(type='AREA',location=pos)
        light=B.context.object
        light.data.energy=energy; light.data.size=size;light.data.color=col
        aim(light)
    op.object.camera_add(location=(.245,-.75,.234))
    scene.camera=B.context.object
    scene.camera.data.lens=77
    aim(scene.camera)
    device='CPU'
    if mode=='auto':
        pref=B.context.preferences.addons['cycles'].preferences
        for api in ['OPTIX','CUDA']:
            try:
                pref.compute_device_type=api
                pref.refresh_devices()
                gpu=next(d for d in pref.devices if d.type==api)
                for d in pref.devices:
                    d.use=d.id==gpu.id
                device=api+' '+gpu.name
                scene.cycles.device='GPU'
                break
            except (TypeError,RuntimeError,StopIteration):
                continue
    scene.render.filepath=os.path.abspath('Bell.png')
    op.render.render(write_still=True)
    with open('device.json','w') as f:
        json.dump({'dimensionsWidthDepthHeight':dims,'selected':device,'blender':B.app.version_string},f)
