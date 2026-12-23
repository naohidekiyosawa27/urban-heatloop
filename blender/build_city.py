"""Original conceptual market district model, built with Blender 4.3.
Run blender -b -t 4 --python blender/build_city.py from project root.
Geometry is schematic and not a surveyed rendering of Gemah Ripah."""
import bpy, math, random, os
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1]; D=P/'dist'/'assets'; D.mkdir(parents=True,exist_ok=True)
random.seed(15)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name, color, met=0, rough=.62):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Metallic'].default_value=met;bs.inputs['Roughness'].default_value=rough
 return m
grass=mat('Sage landscape',(.24,.38,.27)); foundation=mat('Slate plinth',(.15,.21,.23)); road=mat('Asphalt',(.13,.17,.18)); kerb=mat('Concrete',(.63,.68,.66)); concrete=mat('Off white concrete',(.83,.84,.77)); cream=mat('Sandstone',(.83,.69,.50)); dark=mat('Charcoal',(.11,.18,.19)); glass=mat('Blue glazing',(.22,.43,.49),.38,.22); roof=mat('Terracotta',(.49,.19,.10)); green=mat('Plant equipment',(.19,.43,.33)); tank=mat('Brushed steel',(.56,.65,.59),.45,.33); teal=mat('Oxide teal',(.09,.43,.40)); gold=mat('Safety ochre',(.94,.64,.16)); white=mat('Road paint',(.91,.92,.81)); blue=mat('PV cells',(.045,.115,.27),.45,.23); silver=mat('Panel frame',(.61,.74,.77),.5); foliage=[mat('Canopy '+str(i),v) for i,v in enumerate([(.11,.27,.14),(.20,.37,.16),(.31,.49,.21)])]; wood=mat('Tree stems',(.26,.16,.09)); water=mat('Retention pond',(.08,.36,.45),.2,.25)
groups={}
def group(n):
 if n not in groups:
  o=bpy.data.objects.new(n,None); bpy.context.collection.objects.link(o); groups[n]=o
 return groups[n]
def finish(o,name,m,g):
 o.name=name;o.data.materials.append(m);o.parent=group(g);return o
def box(n,x,y,z,a,b,c,m,g='District',rz=0,ry=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.dimensions=(a,b,c);o.rotation_euler=(0,ry,rz);return finish(o,n,m,g)
def cyl(n,x,y,z,r,d,m,g='District',rot=(0,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=d,location=(x,y,z),rotation=rot);return finish(bpy.context.object,n,m,g)
def cone(n,x,y,z,r1,r2,d,m,g='District'):
 bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=r1,radius2=r2,depth=d,location=(x,y,z));return finish(bpy.context.object,n,m,g)
def sphere(n,x,y,z,r,scale,m,g='District'):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r,location=(x,y,z));o=bpy.context.object;o.scale=scale;return finish(o,n,m,g)
def line(n,a,b,r,m,g):
 v=Vector(b)-Vector(a);o=cyl(n,*((Vector(a)+Vector(b))/2),r,v.length,m,g);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def tree(x,y,s=1):
 cyl('Trunk',x,y,.9*s,.12*s,1.8*s,wood)
 sphere('Crown',x,y,2.2*s,1.1*s,(.95,.95,1.15),random.choice(foliage))
def roof_panel(x,y,z,g='PV'):
 box('PV module frame',x,y,z,2.05,1.4,.12,silver,g)
 box('PV module',x,y,z+.075,1.95,1.30,.035,blue,g)
 for k in [-.63,0,.63]:box('Cell busbar',x+k,y,z+.10,.027,1.28,.012,silver,g)
 box('Cell division',x,y,z+.1,1.94,.026,.012,silver,g)
def hall(x,y,w,l,g):
 box('Concrete pad',x,y,.13,w+1,l+1,.25,kerb,g)
 box('Market hall',x,y,1.8,w,l,3.3,cream,g)
 box('Roof slab',x,y,3.55,w+.7,l+.7,.3,dark,g)
 for xx in [x-w/2+1+i*2 for i in range(int(w/2))]:
  box('Front stall opening',xx,y-l/2-.02,1.55,1.55,.07,2.5,dark,g)
  box('Counter',xx,y-l/2-.65,1.05,1.6,1,.18,wood,g)
  box('Awning',xx,y-l/2-.8,2.86,1.98,1.65,.14,random.choice([teal,roof,gold]),g)
 for yy in [y-l/2+1+i*2 for i in range(int(l/2))]:
  box('Side louver',x+w/2+.02,yy,2.25,.08,1.3,1.0,glass,g)
def house(x,y,w,l,h):
 box('House base',x,y,.09,w+.5,l+.5,.18,kerb)
 box('Dwelling',x,y,h/2+.16,w,l,h,random.choice([cream,concrete,kerb]))
 box('Roof',x,y,h+.35,w+.35,l+.35,.3,random.choice([roof,dark,green]))
 for dx in [-w*.25,w*.25]:
  for k in range(max(1,int(h//2))):
   box('Window',x+dx,y-l/2-.025,1.15+k*1.8,w*.28,.06,.85,glass)
 box('Door',x,y-l/2-.04,.8,.7,.08,1.45,dark)
# island and circulation
box('Island foundation',0,0,-.95,76,52,1.5,foundation)
box('Landscape surface',0,0,-.16,75.5,51.5,.32,grass)
box('Main east-west street',0,-9,.04,75,5.8,.10,road)
box('North-south street',-20,0,.055,5.8,51,.11,road)
box('Service access',17,8,.055,4.4,31,.12,road)
for x in range(-35,36,5):box('Lane dash',x,-9,.11,2,.13,.018,white)
for y in range(-23,25,5):box('Lane dash',-20,y,.12,.13,2,.018,white)
for y in [-12.2,-5.8]:box('Sidewalk',0,y,.16,75,.65,.32,kerb)
for x in [-23.2,-16.8]:box('Sidewalk',x,0,.16,.65,50,.3,kerb)
# focal market and cooking hall
hall(-7,5,15,13,'Market')
for y in [1,2.75,4.5,6.25,8,9.75]:
 for x in [-12.3,-10,-7.7,-5.4,-3.1,-.8]:roof_panel(x,y,3.83)
hall(6,-.6,9,7,'Kitchen')
for x in [3.6,6,8.4]:
 box('Kitchen ventilation hood',x,-.8,3.9,1.7,1.6,.55,tank,'Kitchen')
 cyl('Exhaust stack',x,-.8,4.55,.28,1,tank,'Kitchen')
# AD treatment site
box('AD slab',28,7,.15,16,19,.3,kerb,'Digester')
for x,y in [(25,9),(31,11)]:
 cyl('Anaerobic reactor',x,y,2.2,2.35,4.0,green,'Digester')
 cone('Reactor dome',x,y,4.55,2.38,1.1,1.1,tank,'Digester')
 cyl('Inspection cap',x,y,5.2,.33,.48,dark,'Digester')
 sphere('Gas holder',x,y,5.0,1.18,(1,1,.5),green,'Digester')
 for aa in range(0,360,90):
  a=math.radians(aa);box('Support',x+2.12*math.cos(a),y+2.12*math.sin(a),1.25,.22,.22,2.5,dark,'Digester')
box('Sorting shed',27,-.2,1.4,8,4.5,2.5,cream,'Waste')
box('Shed roof',27,-.2,2.85,8.5,5,.32,roof,'Waste')
for i in range(4):
 box('Collection bin',24+i*1.7,-3.1,.65,1.25,1.15,1.25,green,'Waste')
 box('Bin lid',24+i*1.7,-3.1,1.3,1.32,1.23,.13,dark,'Waste')
cyl('Gas buffer horizontal',28,17,1.5,1.1,5.8,tank,'Buffer',(0,math.pi/2,0))
for x in (25.1,30.9):sphere('Buffer end',x,17,1.5,1.1,(.5,1,1),tank,'Buffer')
for x in [26,30]:box('Buffer foot',x,17,.45,.8,1.7,.9,dark,'Buffer')
box('Gas conditioning skid',22,17,1.25,3,3,2.2,teal,'Buffer')
for a,b in [((25,9,4.6),(25,9,5.6)),((25,9,5.6),(25,17,5.6)),((25,17,5.6),(25,17,2.5)),((25,17,2.5),(20,17,2.5)),((20,17,2.5),(20,17,.65)),((20,17,.65),(12,17,.65)),((12,17,.65),(12,1,.65)),((12,1,.65),(10.6,1,.65))]:line('Gas distribution pipe',a,b,.15,gold,'Buffer')
# electric cart
x,y=4,-9
box('Cart frame',x,y,.52,3.5,1.65,.35,dark,'Cart')
box('Electric cab',x-1.05,y,1.25,1.4,1.55,1.05,teal,'Cart')
box('Windscreen',x-1.78,y,1.46,.045,1.25,.68,glass,'Cart')
box('Cargo box',x+.7,y,1,2,1.5,.85,green,'Cart')
for xx in [x-1.05,x+1.05]:
 for yy in [y-.85,y+.85]:
  cyl('Wheel',xx,yy,.43,.43,.28,dark,'Cart',(math.pi/2,0,0));cyl('Rim',xx,yy+( .17 if yy>y else -.17),.43,.21,.05,silver,'Cart',(math.pi/2,0,0))
# electric substation
box('Utility pad',13,-18,.15,7,6,.3,kerb,'Grid')
box('Transformer housing',13,-18,1.25,3.8,2.6,2.2,teal,'Grid')
for i in range(3):
 cyl('Transformer bushing',12+i,-18,2.7,.15,.8,tank,'Grid')
 for k in range(4):cyl('Insulator',12+i,-18,2.45+k*.18,.28,.08,cream,'Grid')
# neighborhood blocks, streets/trees
for x in [-33,-27]:
 for y in [-21,-15,1,8,15,22]:house(x,y,4.7,4.5,random.choice([2.6,3.2,4.6]))
for x in [-13,-5,3]:
 house(x,-20,5.1,6,random.choice([3.2,4.5,5.3]))
for x in [-12,-4,5]:
 house(x,19,5.4,6,random.choice([3.7,5.5,7.2]))
for x in [23,31]:house(x,-20,6,5.8,random.choice([3.5,5.5]))
for x,y in [(x,-14) for x in range(-34,35,5)]+[(x,24) for x in range(-35,36,5)]+[(-15,y) for y in range(-4,24,5)]+[(35,y) for y in range(-3,22,5)]+[(10,10),(9,14),(13,22),(1,-14),(1,11)]:
 tree(x,y,random.uniform(.77,1.15))
box('Retention garden',10,10,.08,5,6,.15,water)
for x in [7.2,12.8]:box('Pond edge',x,10,.19,.5,6.5,.26,kerb)
# Join meshes within semantic groups by material for efficient WebGL.
for g,root in groups.items():
 objs=[o for o in bpy.context.scene.objects if o.parent==root and o.type=='MESH']
 by={}
 for o in objs:by.setdefault(o.data.materials[0].name,[]).append(o)
 for name,items in by.items():
  bpy.ops.object.select_all(action='DESELECT')
  for o in items:o.select_set(True)
  bpy.context.view_layer.objects.active=items[0]
  if len(items)>1:bpy.ops.object.join()
  bpy.context.object.name=g+' / '+name
bpy.ops.wm.save_as_mainfile(filepath=str(P/'blender'/'UrbanHeatLoop.blend'))
bpy.ops.export_scene.gltf(filepath=str(D/'district.glb'),export_format='GLB',export_extras=True)
# Render matching fallback view 
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=False
scene.world.color=(.12,.16,.19)
bpy.ops.object.light_add(type='SUN',location=(0,0,30));sun=bpy.context.object;sun.rotation_euler=(math.radians(25),math.radians(-28),math.radians(-32));sun.data.energy=2.3;sun.data.angle=.12
bpy.ops.object.light_add(type='AREA',location=(-10,-15,45));bpy.context.object.data.energy=2800;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=35
bpy.ops.object.camera_add(location=(72,-80,68));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=97;scene.camera=cam
scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(D/'district-preview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(P/'blender'/'UrbanHeatLoop.blend'));bpy.ops.render.render(write_still=True)
