"""Fixed Blender worker. Input geometry and maps are data only."""
import bpy as B, json, math, sys, os, struct, shutil
import numpy as np
from mathutils import Vector
from pathlib import Path
op=B.ops
op.wm.read_factory_settings(use_empty=True)
scene=B.context.scene
plan=json.loads(Path('plan.json').read_bytes())
project=Path(sys.argv[-2])
op.import_scene.gltf(filepath=os.path.abspath('shell.glb'))
op.import_scene.gltf(filepath=os.path.abspath('Bell.glb'))
for o in B.context.selected_objects:
    if not o.parent:
        o.location+=Vector((5.31,-7.9,2.07))
# Local +Y is toward the front of the room. Face the alarm into the room.
for o in B.context.selected_objects:
    if not o.parent:
        o.location=Vector((5.31,-7.9,2.07))+Vector((-(o.location.x-5.31),-(o.location.y+7.9),o.location.z-2.07))
        from mathutils import Matrix
        o.rotation_euler=(Matrix.Rotation(math.pi,3,'Z')@o.rotation_euler.to_matrix()).to_euler()
def mat(name,colour):
    m=B.data.materials.new(name)
    m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(*colour,1)
    return m
paper=mat('Exercise pages',(.74,.65,.46))
green=mat('Green canvas',(.017,.09,.07))
red=mat('Red canvas',(.27,.035,.02))
ink=mat('Blue ruled lines',(.06,.14,.19))
gold=mat('Cedar',(.58,.29,.062))
def box(pos,size,m):
    op.mesh.primitive_cube_add(size=1,location=pos)
    o=B.context.object
    o.name=m.name
    o.dimensions=size
    o.data.materials.append(m)
for i,(x,z) in enumerate(plan['books']):
    box((x,-z,.746),(.268,.34,.01),red if i%2 else green)
    for sign in [1,-1]:
        box((x,-z+sign*.079,.757),(.254,.149,.012),paper)
        for k in range(9):
            box((x-.081+.021*k,-z+sign*.078,.7632),(.0008,.127,.00035),ink)
    box((x+.176,-z,.746),(.009,.178,.009),gold)
    box((x+.176,-z+.091,.746),(.009,.01,.009),red)
s=scene
s.world=B.data.worlds.new('Dusk')
s.world.color=(.022,.033,.05)

def aim(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
maps={}
cache={}
for name,key,tint in [('Honey','wood_table_001',(1,.89,.73)),('Walnut','wood_table_001',(.45,.34,.29)),('Terrazzo','concrete_floor_02',(.52,.54,.53)),('Lime','plastered_wall_02',(.88,.82,.69)),('Jade','plastered_wall_02',(.13,.31,.26))]:
 maps[name]=(key,tint)
 m=B.data.materials[name];m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links.new;n.clear()
 bs=n.new('ShaderNodeBsdfPrincipled');l(bs.outputs[0],n.new('ShaderNodeOutputMaterial').inputs[0])
 for tag in ['Diffuse','nor_gl','Rough']:
  k=key+'_'+tag
  if k not in cache:
   im=B.data.images.load(str(project/'Assets/Resources/PBR'/(k+'.bytes')));cache[k]=im
   if tag!='Diffuse':im.colorspace_settings.name='Non-Color'
  tex=n.new('ShaderNodeTexImage');tex.image=cache[k];out=tex.outputs[0]
  if tag=='Diffuse':
   mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*tint,1);l(out,mix.inputs[1]);l(mix.outputs[0],bs.inputs[0])
  elif tag=='Rough':l(out,bs.inputs['Roughness'])
  else:
   no=n.new('ShaderNodeNormalMap');no.inputs[0].default_value=.75;l(out,no.inputs[1]);l(no.outputs[0],bs.inputs['Normal'])
B.context.view_layer.update()
# Export only the furnished geometry. Retain base textures for the Unity editor.
op.export_scene.gltf(filepath=os.path.abspath('Classroom.glb'),export_format='GLB',export_apply=True)
assets=Path('Unity/Assets/RoomSource')
assets.mkdir(parents=True)
materials=[]
ids={}
def surface(m):
    if m.name in ids:return ids[m.name]
    i=len(materials);ids[m.name]=i
    nodes=m.node_tree.nodes
    shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    def tex(pin):
        for link in pin.links:
            n=link.from_node
            if n.type=='TEX_IMAGE' and n.image and n.image.packed_file:return n.image.packed_file.data
            for inp in n.inputs:
                t=tex(inp)
                if t:return t
    color=list(shader.inputs[0].default_value[:3])
    if m.name in maps:
        key,color=maps[m.name]
        for tag in ['Diffuse','nor_gl','Rough']:
            shutil.copyfile(project/'Assets/Resources/PBR'/(key+'_'+tag+'.bytes'),assets/(key+'_'+tag+'.bytes'))
    else:
        key='M'+str(i)
        raw=tex(shader.inputs[0])
        if raw:
            (assets/(key+'_Diffuse.bytes')).write_bytes(raw)
            if shader.inputs[0].links[0].from_node.type=='TEX_IMAGE':color=[1,1,1]
            else:
                for pin in shader.inputs[0].links[0].from_node.inputs:
                    if pin.type=='RGBA' and not pin.links:color=list(pin.default_value[:3])
        else:key=''
    materials.append(dict(label=m.name,key=key,rgb=color,metal=shader.inputs['Metallic'].default_value,rough=shader.inputs['Roughness'].default_value))
    return i
meshes=[o for o in scene.objects if o.type=='MESH']
with (assets/'Room.bytes').open('wb') as f:
    def integer(i):f.write(struct.pack('<i',i))
    integer(len(meshes))
    for o in meshes:
        name=o.name.encode();integer(len(name));f.write(name)
        me=o.data;me.calc_loop_triangles()
        M=np.array(o.matrix_world)
        points=np.array([v.co[:] for v in me.vertices])@M[:3,:3].T+M[:3,3]
        # Blender X,Y,Z to Unity X,Z,-Y. Invert triangle winding.
        data=[]
        uv=me.uv_layers.active
        normalMatrix=np.linalg.inv(M[:3,:3]).T
        for loop in me.loops:
            x,y,z=points[loop.vertex_index]
            a,b,c=normalMatrix@np.array(loop.normal)
            length=max(1e-10,math.sqrt(a*a+b*b+c*c))
            u,v=uv.data[loop.index].uv if uv else (0,0)
            data.append((x,z,-y,a/length,c/length,-b/length,u,v))
        integer(len(data));f.write(np.array(data,dtype='<f4').tobytes())
        groups={}
        for t in me.loop_triangles:
            groups.setdefault(t.material_index,[]).extend(reversed(t.loops[:]))
        integer(len(groups))
        for j,faces in groups.items():
            integer(surface(me.materials[j]));integer(len(faces));f.write(np.array(faces,dtype='<i4').tobytes())
(assets/'Materials.json').write_text(json.dumps(dict(items=materials)))
day=plan['light']=='day'
def light(pos,at,power,c,size,kind='AREA'):
 op.object.light_add(type=kind,location=pos);o=B.context.object;o.data.energy=power;o.data.color=c;aim(o,at)
 if kind=='AREA':o.data.size=size
 else:o.data.spot_size=size;o.data.spot_blend=.8
 return o.data
light((4,-.55,2.35),(4,-4,.6),390 if day else 42,(.69,.83,1),3)
light((2.5,-4,2.93),(2,-4,0),95 if day else 32,(1,.83,.59),1.6)
light((6.4,-6,2.9),(5,-4,1),32 if day else 12,(.5,.72,1),1.4)
op.object.camera_add(location=(6.6,-6.8,1.59))
s.camera=B.context.object
s.camera.data.lens=22
aim(s.camera,(1.78,-3.4,1.18))
s.render.engine='CYCLES'
s.cycles.samples=20;s.cycles.max_bounces=2;s.cycles.use_denoising=False
s.render.resolution_x=1024;s.render.resolution_y=680;s.render.resolution_percentage=100
mode=sys.argv[-1]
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
s.render.filepath=os.path.abspath('Classroom.png')
op.render.render(write_still=True)
Path('render.json').write_text(json.dumps(dict(selected=device,objects=len(meshes),materials=len(materials))))

# Fixed secondary views from the same furnished scene. Never relight for QA.
for view,position,target,lens in [
    ('Desks',(3.55,-2.78,1.33),(2.47,-1.62,.78),39),
    ('Exit',(2.1,-3.17,1.57),(4.8,-7.84,1.63),27)
]:
    s.camera.location=position
    s.camera.data.lens=lens
    aim(s.camera,target)
    s.render.filepath=os.path.abspath(view+'.png')
    op.render.render(write_still=True)
