import bpy,json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1]
pins={'Market':[-7,5,-5],'PV':[-7,5.3,-10],'Kitchen':[6,5.7,.6],'Digester':[30,6.7,-11],'Waste':[27,3.5,2],'Buffer':[28,4,-17],'Cart':[4,2.6,9],'Grid':[13,4,18]}
# Three coordinate x,y,z maps Blender x,-z,y
def project(p):
 x,y,z=p; v=world_to_camera_view(bpy.context.scene,bpy.context.scene.camera,Vector((x,-z,y)));return [v.x,1-v.y]
flows=[('pv',[[-7,4.6,-4],[-7,.6,4],[6,.6,4],[6,3.3,.6]],'#f7c968'),('gas',[[30,5,-11],[28,3,-17],[16,1,-17],[12,1,-1],[6,3,.6]],'#80e0ad'),('waste',[[-7,1,3],[-7,.6,9],[17,.6,9],[17,.6,2],[27,1,2]],'#7abce8'),('grid',[[13,2,18],[13,.6,10],[6,.6,10],[6,3,.6]],'#bdafef')]
(P/'dist/assets/projection.json').write_text(json.dumps({'pins':{k:project(v) for k,v in pins.items()},'flows':[{'key':k,'points':[project(p) for p in ps],'color':c} for k,ps,c in flows]}))
