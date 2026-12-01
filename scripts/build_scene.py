"""Build a reviewed, metre-based plan from an empty Blender scene."""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
parser=argparse.ArgumentParser()
parser.add_argument('--scene',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--quality',choices=['preview','final'],default='preview')
parser.add_argument('--device',choices=['auto','cpu'],default='auto')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
data=json.loads(args.scene.read_text(encoding='utf-8'))
assert data['units']=='metres' and data['review']['status']=='ready'
out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
(out/'renders').mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
import primitives as p

scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='METERS'
scene.render.engine='CYCLES';scene.cycles.use_denoising=True
scene.cycles.samples=24 if args.quality=='preview' else 96
scene.cycles.adaptive_threshold=.065 if args.quality=='preview' else .018
scene.cycles.max_bounces=8;scene.cycles.transmission_bounces=6
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.film_transparent=False
bpy.context.preferences.filepaths.save_version=0
scene.cycles.device='CPU'
prefs=bpy.context.preferences.addons['cycles'].preferences
for backend in ([] if args.device=='cpu' else ['METAL','OPTIX','CUDA','HIP','ONEAPI']):
    try:
        prefs.compute_device_type=backend;prefs.refresh_devices()
        for device in prefs.devices:device.use=device.type==backend
        if any(d.use for d in prefs.devices):scene.cycles.device='GPU';break
    except (TypeError,RuntimeError):continue


def collection(name):
    coll=bpy.data.collections.new(name);scene.collection.children.link(coll);return coll


floors={f['id']:collection(f"{f['id']} / {f.get('name',f['id'])}") for f in data['floors']}
roofs={f['id']:collection(f"Roof {f['id']} / Ceiling") for f in data['floors']}
env=collection('Environment / Lighting')
views=[];wall_count=0;item_count=0;opening_count=0


def wall_segment(wall, height):
    global opening_count
    a=Vector(wall['start']);b=Vector(wall['end']);delta=b-a
    length=delta.length;axis=delta.normalized();angle=math.atan2(axis.y,axis.x)
    thickness=wall['thickness'];name=wall['id']
    def block(s0,s1,z0,z1,material=p.WALL,depth=None,label='wall'):
        if s1-s0<.0001 or z1-z0<.0001:return
        pos=a+axis*((s0+s1)/2)
        return p.box(name+'/'+label,(pos.x,pos.y,(z0+z1)/2),(s1-s0,depth or thickness,z1-z0),material,.005,angle)
    cursor=0
    for op in sorted(wall.get('openings',[]),key=lambda o:o['offset']):
        s=op['offset'];e=s+op['width'];low=op['sill'];high=op['head']
        block(cursor,s,0,height);block(s,e,0,low);block(s,e,high,height)
        if op['kind']=='window':
            panes=max(1,round(op['width']/.9))
            for i in range(panes):block(s+i*op['width']/panes,e-(panes-1-i)*op['width']/panes,low,high,p.GLASS,.012,'glazing')
            for i in range(panes+1):
                x=s+i*op['width']/panes;block(x-.018,x+.018,low,high,p.BLACK,.055,'frame')
            for z in (low,high):block(s,e,z-.018,z+.018,p.BLACK,.06,'frame')
            block(s-.025,e+.025,low-.035,low,p.STONE,thickness+.08,'sill')
        elif op['kind']=='door':
            for x in (s,e):block(x-.025,x+.025,low,high,p.OAK,.12,'door frame')
            block(s,e,high-.035,high+.025,p.OAK,.12,'door frame')
            if not op.get('open',False):block(s+.035,e-.035,low,high-.045,p.OAK,.045,'door panel')
        cursor=e;opening_count+=1
    block(cursor,length,0,height)


def furniture(item, floor):
    global item_count
    kind=item['kind'];name=item['id'];w,d,h=item['size'];material=getattr(p,item.get('material','OAK'))
    before=set(bpy.data.objects);p.BASE=0
    if kind=='cabinet':p.cabinet(name,0,0,w,d,h,material,doors=max(1,round(w/.5)))
    elif kind=='bed':
        p.bed(name,0,0,w)
        for obj in set(bpy.data.objects)-before:obj.matrix_world=Matrix.Diagonal((1,d/2.2,h/1.47,1))@obj.matrix_world
    elif kind=='chair':
        p.chair(name,0,0,m=material)
        for obj in set(bpy.data.objects)-before:obj.matrix_world=Matrix.Diagonal((w/.6,d/.6,h/.9,1))@obj.matrix_world
    elif kind=='sofa':
        p.box(name+' base',(0,0,h*.18),(w,d*.94,h*.25),p.WALNUT,.06)
        count=max(1,round(w/1.05));seat_w=(w-.26)/count
        for i in range(count):
            x=-w/2+.13+seat_w*(i+.5)
            p.box(name+' seat',(x,-d*.04,h*.43),(seat_w-.025,d*.82,h*.26),material,.09)
            p.box(name+' back',(x,d*.36,h*.73),(seat_w-.025,d*.20,h*.53),material,.08)
        for x in (-w/2+.08,w/2-.08):p.box(name+' arm',(x,0,h*.54),(.16,d,h*.55),material,.07)
        for x,mat in [(-w*.28,p.OLIVE),(w*.28,p.CLAY)]:p.box(name+' cushion',(x,d*.12,h*.77),(.40,.17,.42),mat,.07)
    elif kind=='table':
        p.box(name+' top',(0,0,h-.035),(w,d,.07),material,.035)
        for x in (-w*.35,w*.35):
            for y in (-d*.32,d*.32):p.rod(name+' leg',(x,y,.02),(x,y,h-.07),.027,p.WALNUT)
    elif kind=='rug':p.rug(name,0,0,w,d,material)
    elif kind=='plant':p.plant(name,0,0,h=h)
    elif kind=='toilet':p.toilet(name,0,0)
    elif kind=='basin':p.basin(name,0,0,.045,w,d);p.faucet(name+' tap',0,d*.4,.05,-math.pi/2)
    elif kind=='lamp':p.lamp(name,0,0,0)
    elif kind=='stairs':
        count=max(2,math.ceil(h/.18));tread=d/count
        for i in range(count):p.box(name+' step',(0,-d/2+(i+.5)*tread,(i+.5)*h/count),(w,tread+.008,h/count),material,.008)
        for x in (-w/2,w/2):
            for i in range(count):
                p.rod(name+' handrail',(x,-d/2+i*tread,1+i*h/count),(x,-d/2+(i+1)*tread,1+(i+1)*h/count),.025,p.OAK)
            for i in range(0,count,3):
                y=-d/2+(i+.5)*tread;z=(i+1)*h/count
                p.rod(name+' baluster',(x,y,z),(x,y,z+.95),.012,p.BRASS)
    else:p.box(name,(0,0,h/2),(w,d,h),material,.018)
    transform=Matrix.Translation(Vector((item['position'][0],item['position'][1],item['position'][2]+floor['elevation'])))@Matrix.Rotation(math.radians(item.get('rotation_deg',0)),4,'Z')
    for obj in set(bpy.data.objects)-before:
        obj.matrix_world=transform@obj.matrix_world
        obj['item_id']=item['id'];obj['floor_id']=floor['id']
        for fid in item.get('visible_on',[]):
            if obj.name not in floors[fid].objects:floors[fid].objects.link(obj)
    p.BASE=floor['elevation'];item_count+=1


def camera(name, floor_id, loc, target, ortho=None, lens=25, ceiling=False):
    c=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,c);env.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    if ortho:c.type='ORTHO';c.ortho_scale=ortho
    c.lens=lens;c.clip_end=1000
    views.append({'name':name,'floor':floor_id,'camera':o,'ceiling':ceiling})
    return o


for floor in data['floors']:
    fid=floor['id'];p.ACTIVE=floors[fid];p.BASE=floor['elevation'];p.H=floor['height']
    points=[pt for slab in floor['slabs'] for pt in slab['outline']]
    for i,slab in enumerate(floor['slabs']):
        p.prism(f'{fid}/slab-{i}',slab['outline'],-.2,-.03,p.WALL)
        if slab.get('material','OAK')=='OAK':p.timberfloor(slab['outline'])
        else:p.prism(f'{fid}/finish-{i}',slab['outline'],-.025,0,getattr(p,slab['material']))
    for wall in floor.get('walls',[]):
        if 'polygon' in wall:p.prism(fid+'/'+wall['id'],wall['polygon'],wall.get('z0',0),wall.get('z1',floor['height']),p.WALL)
        else:wall_segment(wall,floor['height'])
        wall_count+=1
    for item in floor.get('items',[]):furniture(item,floor)
    p.ACTIVE=roofs[fid]
    for i,ceiling in enumerate(floor.get('ceilings',[])):
        p.prism(fid+f'/ceiling-{i}',ceiling['outline'],floor['height'],floor['height']+.16,p.WALL)
    xmin=min(v[0] for v in points);xmax=max(v[0] for v in points)
    ymin=min(v[1] for v in points);ymax=max(v[1] for v in points)
    x=(xmin+xmax)/2;y=(ymin+ymax)/2;e=floor['elevation'];size=max(xmax-xmin,ymax-ymin)
    p.ACTIVE=env;p.BASE=0
    p.area(fid+'/daylight',(xmin-3,ymax+2,e+floor['height']+5),(x,y,e),1300,7,color='F5F6FF')
    p.area(fid+'/fill',(xmax+2,ymin-2,e+floor['height']+3),(x,y,e),900,6,color='FFF1D6')
    p.ACTIVE=floors[fid];p.BASE=e
    p.area(fid+'/interior',(x,y,floor['height']-.08),(x,y,0),max(100,(xmax-xmin)*(ymax-ymin)*9),max(1,size*.6))
    camera(fid+'-axon',fid,(x+size,y-size,e+size*1.25),(x,y,e+.7),size*1.55)
    camera(fid+'-top',fid,(x,y,e+size*2),(x,y,e),size*1.16)

for i,c in enumerate(data.get('cameras',[])):
    floor=next(f for f in data['floors'] if f['id']==c['floor'])
    def elevated(pt):return (pt[0],pt[1],pt[2]+floor['elevation'])
    camera(c['floor']+f'-interior-{i+1:02}',c['floor'],elevated(c['position']),elevated(c['target']),lens=c.get('lens',25),ceiling=True)

world=bpy.data.worlds.new('Soft daylight');world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.64,.72,.82,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.45;scene.world=world
p.ACTIVE=env;p.BASE=0
all_pts=[q for f in data['floors'] for s in f['slabs'] for q in s['outline']]
bottom=min(f['elevation'] for f in data['floors'])
cx=(min(q[0] for q in all_pts)+max(q[0] for q in all_pts))/2
cy=(min(q[1] for q in all_pts)+max(q[1] for q in all_pts))/2
p.box('Presentation ground',(cx,cy,bottom-.29),(200,200,.1),p.WHITE,0)
text=bpy.data.texts.new('README / Viewing')
text.write(data['title']+'\n\nEach floor and its roof have separate collections. Floor files open in their own camera view.\n\n'+'\n'.join(data.get('assumptions',[])))


def show(view):
    for fid,c in floors.items():c.hide_viewport=fid!=view['floor'];c.hide_render=c.hide_viewport
    for fid,c in roofs.items():c.hide_viewport=fid!=view['floor'] or not view['ceiling'];c.hide_render=c.hide_viewport
    # Keep only the approach to the landing in isolated upper-floor views.
    elevation=next(f['elevation'] for f in data['floors'] if f['id']==view['floor'])
    for obj in scene.objects:
        owner=obj.get('floor_id')
        if owner:
            owner_z=next(f['elevation'] for f in data['floors'] if f['id']==owner)
            lowest=min((obj.matrix_world@Vector(corner)).z for corner in obj.bound_box)
            hidden=owner_z<elevation and lowest<elevation-.25
            obj.hide_render=hidden;obj.hide_viewport=hidden
    scene.camera=view['camera']
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
                area.spaces.active.clip_end=1000


for obj in bpy.context.selected_objects:obj.select_set(False)
bpy.context.view_layer.update()
scene.render.resolution_x=1100 if args.quality=='preview' else 2200
scene.render.resolution_y=900 if args.quality=='preview' else 1800
show(views[0]);bpy.ops.wm.save_as_mainfile(filepath=str(out/'model.blend'))
for floor in data['floors']:
    show(next(v for v in views if v['name']==floor['id']+'-axon'))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/('floor-'+floor['id']+'.blend')))

invalid=[o.name for o in scene.objects if o.type=='MESH' and any(not math.isfinite(v) for vert in o.data.vertices for v in vert.co)]
report={'passed':not invalid,'invalid_meshes':invalid,'source_sha256':data['source_sha256'],
        'floors':len(floors),'walls':wall_count,'openings':opening_count,'items':item_count,
        'objects':len(scene.objects),'quality':args.quality,
        'external_images':[im.filepath for im in bpy.data.images if im.source=='FILE' and not im.packed_file],
        'scope':'Finite mesh coordinates and object counts. Plan accuracy and circulation require visual overlay/render review.'}
(out/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2), encoding='utf-8')
assert report['passed'] and not report['external_images']
for view in views:
    show(view)
    scene.render.filepath=str(out/'renders'/(view['name']+'.png'))
    print('RENDER_START',view['name'],flush=True)
    bpy.ops.render.render(write_still=True)
    print('RENDER_COMPLETE',view['name'],flush=True)
print('BUILD_COMPLETE',len(scene.objects),flush=True)
