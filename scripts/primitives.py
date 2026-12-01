"""Reusable procedural materials and furniture; no house coordinates or scene loading.
Derived from the project library. Set ACTIVE, BASE and H before creating geometry.
"""
import bpy, math, random
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ACTIVE = None
BASE = 0.0
H = 2.8
def move(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    ACTIVE.objects.link(o)
    return o

def rgb(s):
    v=[int(s[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4 for c in v)

def mat(name,color,rough=.5,metal=0,texture=None):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb(color),1); m.use_nodes=True
    n=m.node_tree.nodes; l=m.node_tree.links;p=n.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb(color),1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if texture:
        tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=texture[0]
        tex.inputs['Detail'].default_value=3
        co=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY'
        v.inputs[1].default_value=texture[1]; l.new(co.outputs['Generated'],v.inputs[0]);l.new(v.outputs['Vector'],tex.inputs['Vector'])
        ramp=n.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position=.18; ramp.color_ramp.elements[1].position=.82
        ramp.color_ramp.elements[0].color=(*rgb(texture[2]),1);ramp.color_ramp.elements[1].color=(*rgb(color),1)
        l.new(tex.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
        bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.2;bump.inputs['Distance'].default_value=texture[3]
        l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    return m

WALL=mat('01 Warm mineral plaster','EAE5DA',.82,texture=(70,(1,1,1),'DFD8CD',.006))

WHITE=mat('02 Chalk lacquer','EEEAE0',.34)

OAK=mat('03 Natural oak','BFA17D',.43,texture=(4,(35,35,1.5),'A58562',.004))

WALNUT=mat('04 Smoked walnut','74533B',.4,texture=(4,(3,35,3),'453224',.005))

STONE=mat('05 Honed limestone','DAD1BC',.46,texture=(6,(1,1,4),'B6AC96',.008))

FABRIC=mat('06 Oatmeal boucle','E4DCCC',.92,texture=(150,(1,1,1),'C8BEAE',.012))

LINEN=mat('07 Warm linen','C6B79E',.96,texture=(180,(1,1,1),'A99A83',.006))

BEDDING=mat('08 Ivory cotton','F1ECE1',.98,texture=(170,(1,1,1),'DED7CB',.004))

CLAY=mat('09 Terracotta textile','A9674D',.8,texture=(100,(1,1,1),'88513D',.008))

OLIVE=mat('10 Sage textile','7D8974',.86,texture=(140,(1,1,1),'606B5A',.008))

BRASS=mat('11 Brushed bronze','95764F',.29,.75)

BLACK=mat('12 Graphite','242723',.32,.2)

GLASS=mat('13 Clear glass','EBF5F2',.06)

GLASS.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=1

GLASS.node_tree.nodes.get('Principled BSDF').inputs['IOR'].default_value=1.46

MIRROR=mat('14 Mirror','E6E8E7',.04,1)

LEAF=mat('15 Leaf','4A6740',.55)

LEAF2=mat('16 Young leaves','788958',.6)

SOIL=mat('17 Soil','3A3028',1)

TILE=mat('18 Porcelain','C5C1B6',.53,texture=(45,(1,1,1),'B8B3A8',.005))

GROUT=mat('19 Grout','AAA498',.86)

PAPER=mat('20 Paper','E4DCC9',.9)

EMIT=mat('21 Warm luminous','FFF0D1',.5)

EMIT.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(*rgb('FFE8BE'),1)

EMIT.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=3

SCREEN=mat('22 Display','182422',.2,.3)

def assign(o,m):o.data.materials.append(m)

def bevel(o,r=.025):
    if r:
        mod=o.modifiers.new('Soft manufactured edges','BEVEL');mod.width=r;mod.segments=3
        mod=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o

def box(name,loc,size,m,r=.018,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(loc[0],loc[1],loc[2]+BASE),rotation=(0,0,rot))
    o=move(bpy.context.object);o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);assign(o,m)
    bevel(o,min(r,min(size)*.45));return o

def uv(name,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=(loc[0],loc[1],loc[2]+BASE))
    o=move(bpy.context.object);o.name=name;o.scale=scale;assign(o,m)
    for p in o.data.polygons:p.use_smooth=True
    return o

def cyl(name,loc,r,depth,m,r2=None):
    if r2 is None:bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=depth,location=(loc[0],loc[1],loc[2]+BASE))
    else:bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r,radius2=r2,depth=depth,location=(loc[0],loc[1],loc[2]+BASE))
    o=move(bpy.context.object);o.name=name;assign(o,m);bevel(o,min(.01,r*.15))
    for p in o.data.polygons:p.use_smooth=True
    return o

def rod(name,a,b,r,m):
    mid=tuple((a[i]+b[i])/2 for i in range(3));o=cyl(name,mid,r,(Vector(b)-Vector(a)).length,m)
    o.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('Z','Y').to_euler();return o

def curve(name,pts,r,m):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=3
    s=data.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for p,co in zip(s.bezier_points,pts):p.co=(co[0],co[1],co[2]+BASE);p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,data);ACTIVE.objects.link(o);assign(o,m);return o

def prism(name,points,z0,z1,m,r=0):
    # Triangulate concave CAD outlines without changing XY coordinates.
    pts=[]
    for p in points:
        if not pts or (Vector(p)-Vector(pts[-1])).length>1e-6:pts.append(p)
    if (Vector(pts[0])-Vector(pts[-1])).length<1e-6:pts.pop()
    n=len(pts);v=[(p[0],p[1],z+BASE) for z in (z0,z1) for p in pts]
    vectors=[Vector((p[0],p[1],0)) for p in pts];faces=[]
    for tri in tessellate_polygon([vectors]):
        ids=[q if isinstance(q,int) else min(range(n),key=lambda i:(vectors[i]-q).length) for q in tri]
        faces.extend([tuple(reversed(ids)),tuple(i+n for i in ids)])
    faces.extend([(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);ACTIVE.objects.link(o);assign(o,m)
    # Recalculate normals because CAD hatch windings differ.
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
    bevel(o,r);return o

def area(name,loc,target,power,size,color='FFF1D6',shape='DISK',size_y=None):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape=shape;d.size=size;d.color=rgb(color)
    if size_y is not None:d.size_y=size_y
    o=bpy.data.objects.new(name,d);ACTIVE.objects.link(o);o.location=(loc[0],loc[1],loc[2]+BASE)
    o.visible_camera=False;o.visible_glossy=False;o.visible_transmission=False
    o.rotation_euler=(Vector((target[0],target[1],target[2]+BASE))-o.location).to_track_quat('-Z','Y').to_euler()
    return o

def rug(name,x,y,w,d,m=LINEN):
    box(name,(x,y,.022),(w,d,.026),m,.018)
    for xx in (x-w/2+.065,x+w/2-.065):box(name+' woven border',(xx,y,.037),(.018,d-.08,.003),FABRIC,.001)
    for yy in (y-d/2+.065,y+d/2-.065):box(name+' woven border',(x,yy,.037),(w-.08,.018,.003),FABRIC,.001)

def book(name,x,y,z,w=.22,d=.29,color=None,rot=0):
    m=color or OAK;box(name+' cover',(x,y,z+.026),(w,d,.053),m,.004,rot);box(name+' pages',(x,y,z+.028),(w-.016,d-.01,.036),PAPER,.001,rot)

def vase(name,x,y,z,scale=.22,m=STONE):
    uv(name+' ceramic body',(x,y,z+scale*.6),(scale*.43,scale*.43,scale*.60),m)
    cyl(name+' neck',(x,y,z+scale*1.13),scale*.18,scale*.4,m)
    cyl(name+' dark opening',(x,y,z+scale*1.335),scale*.13,.003,SOIL)

def plant(name,x,y,z=0,h=1.3):
    r=h*.16;cyl(name+' pot',(x,y,z+r),r*.85,r*2,STONE,r)
    cyl(name+' soil',(x,y,z+r*2+.003),r*.9,.015,SOIL)
    for k in range(5):
        ang=k*2.4;tip=(x+math.cos(ang)*h*.16,y+math.sin(ang)*h*.16,z+h*(.70+.06*k))
        rod(name+' stem',(x,y,z+r*2),tip,.009,WALNUT)
        for j in range(3):
            zz=tip[2]-j*h*.115;a=ang+j*1.8
            leaf=uv(name+' leaf',(tip[0]+math.cos(a)*h*.07,tip[1]+math.sin(a)*h*.07,zz),(h*.065,h*.17,h*.018),LEAF if k%2 else LEAF2)
            leaf.rotation_euler=(.35,.45,a)

def artwork(name,x,y,z,w,h,rot=0):
    # Small code-native abstract composition on canvas. Local front faces -Y.
    before=set(bpy.data.objects)
    box(name+' frame',(0,0,0),(w,.045,h),WALNUT,.01)
    box(name+' canvas',(0,-.027,0),(w-.06,.01,h-.06),PAPER,.001)
    o=uv(name+' organic clay',(-w*.17,-.036,h*.12),(w*.22,.007,h*.25),CLAY)
    uv(name+' sage shape',(w*.14,-.046,-h*.15),(w*.26,.007,h*.18),OLIVE)
    box(name+' fine line',(w*.15,-.06,h*.15),(.015,.006,h*.51),WALNUT,.002,rot=-.25)
    for o in set(bpy.data.objects)-before:
        # Initial positions include BASE; transform in XY only.
        px,py=o.location.x,o.location.y;o.location.x=x+px*math.cos(rot)-py*math.sin(rot);o.location.y=y+px*math.sin(rot)+py*math.cos(rot);o.location.z+=z;o.rotation_euler[2]+=rot

def cabinet(name,x,y,w,d,h,m=OAK,rot=0,z=0,doors=3):
    before=set(bpy.data.objects)
    box(name+' carcass',(0,0,z+h/2),(w,d,h),m,.017)
    for i in range(doors):
        xx=-w/2+(i+.5)*w/doors
        box(name+' front',(xx,-d/2-.014,z+h/2+.025),(w/doors-.018,.025,h-.08),WHITE if m==WHITE else m,.009)
        if h>1.2:box(name+' bronze pull',(xx+w/doors*.28,-d/2-.04,z+1.05),(.014,.028,.20),BRASS,.005)
    box(name+' toe recess',(0,-d/2+.025,z+.05),(w-.06,.05,.09),BLACK,.004)
    for o in set(bpy.data.objects)-before:
        px,py=o.location.x,o.location.y;o.location.x=x+px*math.cos(rot)-py*math.sin(rot);o.location.y=y+px*math.sin(rot)+py*math.cos(rot);o.rotation_euler[2]+=rot

def bed(name,x,y,w=1.8,rot=0):
    before=set(bpy.data.objects)
    rug(name+' rug',0,-.05,w+.7,2.55,BEDDING)
    box(name+' walnut platform',(0,0,.23),(w+.12,2.18,.27),WALNUT,.07)
    box(name+' upholstered headboard',(0,1.04,.79),(w+.26,.14,1.36),LINEN,.055)
    for xx in (-w/2+.1,w/2-.1):
        for yy in (-.90,.88):cyl(name+' leg',(xx,yy,.105),.045,.19,WALNUT)
    box(name+' mattress',(0,0,.46),(w,2.05,.24),BEDDING,.09)
    # Gently undulating duvet mesh with draped sides and turned-down top.
    nx,ny=36,42;verts=[];faces=[]
    for j in range(ny+1):
        yy=-1.07+j/ny*1.6
        for i in range(nx+1):
            xx=-w/2-.045+i/nx*(w+.09)
            edge=max(0,(abs(xx)-(w/2-.13))/.175)
            zz=.635-.16*edge**1.8+.014*math.sin(xx*23+yy*8)+.009*math.cos(yy*27+xx*7)
            if yy<-.94:zz-=(-.94-yy)*1.2
            verts.append((xx,yy,zz+BASE))
    for j in range(ny):
        for i in range(nx):a=j*(nx+1)+i;faces.append((a,a+1,a+nx+2,a+nx+1))
    me=bpy.data.meshes.new(name+' cloth');me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name+' draped duvet',me);ACTIVE.objects.link(o);assign(o,BEDDING)
    for p in me.polygons:p.use_smooth=True
    so=o.modifiers.new('Duvet loft','SOLIDIFY');so.thickness=.025
    box(name+' folded cover',(0,.46,.67),(w-.05,.31,.075),BEDDING,.05)
    box(name+' sage bed throw',(0,-.62,.665),(w+.035,.48,.043),OLIVE,.028)
    count=2 if w>1.4 else 1
    for i in range(count):
        px=(i-(count-1)/2)*.76
        o=box(name+' pillow',(px,.76,.70),(.73 if count==2 else .85,.46,.16),BEDDING,.079);o.rotation_euler[2]=.035 if i else -.035
        o=box(name+' accent cushion',(px,.59,.82),(.55,.15,.38),LINEN,.068);o.rotation_euler[0]=-.23
    for o in set(bpy.data.objects)-before:
        px,py=o.location.x,o.location.y;o.location.x=x+px*math.cos(rot)-py*math.sin(rot);o.location.y=y+px*math.sin(rot)+py*math.cos(rot);o.rotation_euler[2]+=rot

def lamp(name,x,y,z):
    cyl(name+' foot',(x,y,z+.02),.12,.04,BRASS);cyl(name+' stem',(x,y,z+.21),.016,.36,BRASS)
    cyl(name+' fabric shade',(x,y,z+.40),.19,.24,EMIT,.12)
    area(name+' glow',(x,y,z+.31),(x,y,z),25,.23)

def chair(name,x,y,rot=0,m=LINEN):
    before=set(bpy.data.objects)
    box(name+' seat',(0,0,.465),(.46,.45,.095),m,.065)
    # Curved upholstered back made of a smooth band.
    verts=[];faces=[];N=24
    for z in (.51,.84):
        for i in range(N+1):
            a=math.radians(20+140*i/N);verts.append((.27*math.cos(a),.29*math.sin(a),z+BASE))
    for i in range(N):faces.append((i,i+1,i+N+2,i+N+1))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name+' curved back',me);ACTIVE.objects.link(o);assign(o,m)
    so=o.modifiers.new('Upholstery','SOLIDIFY');so.thickness=.065;bevel(o,.025)
    for p in me.polygons:p.use_smooth=True
    for xx in (-.16,.16):
        for yy in (-.16,.16):rod(name+' oak leg',(xx*1.16,yy*1.16,.03),(xx,yy,.44),.018,WALNUT)
    for o in set(bpy.data.objects)-before:
        px,py=o.location.x,o.location.y;o.location.x=x+px*math.cos(rot)-py*math.sin(rot);o.location.y=y+px*math.sin(rot)+py*math.cos(rot);o.rotation_euler[2]+=rot

def faucet(name,x,y,z,rot=0):
    pts=[(x,y,z),(x,y,z+.26),(x+.07*math.cos(rot),y+.07*math.sin(rot),z+.36),(x+.18*math.cos(rot),y+.18*math.sin(rot),z+.32),(x+.18*math.cos(rot),y+.18*math.sin(rot),z+.21)]
    curve(name,pts,.016,BRASS)

def basin(name,x,y,z,w=.58,d=.39):
    box(name+' outer',(x,y,z),(w,d,.09),WHITE,.075)
    box(name+' bowl',(x,y,z+.048),(w-.10,d-.09,.013),STONE,.06)
    cyl(name+' drain',(x,y,z+.06),.028,.004,BRASS)

def toilet(name,x,y,rot=0):
    before=set(bpy.data.objects)
    uv(name+' pedestal',(0,-.01,.22),(.20,.26,.22),WHITE)
    uv(name+' ceramic bowl',(0,-.07,.395),(.28,.39,.16),WHITE)
    uv(name+' seat',(0,-.10,.503),(.266,.35,.027),WHITE)
    box(name+' tank',(0,.20,.61),(.46,.20,.59),WHITE,.085)
    cyl(name+' flush',(0,.20,.91),.027,.008,BRASS)
    for o in set(bpy.data.objects)-before:
        px,py=o.location.x,o.location.y;o.location.x=x+px*math.cos(rot)-py*math.sin(rot);o.location.y=y+px*math.sin(rot)+py*math.cos(rot);o.rotation_euler[2]+=rot

def tiles(name,x0,y0,x1,y1,z=0,size=.6,m=TILE):
    box(name+' bed',((x0+x1)/2,(y0+y1)/2,z-.012),(x1-x0,y1-y0,.025),GROUT,.001)
    nx=math.ceil((x1-x0)/size);ny=math.ceil((y1-y0)/size)
    for i in range(nx):
        for j in range(ny):
            a=x0+i*size;b=min(a+size,x1);c=y0+j*size;d=min(c+size,y1)
            box(name,((a+b)/2,(c+d)/2,z+.006),(b-a-.006,d-c-.006,.018),m,.003)

def timberfloor(outline,z=0):
    floor=prism('Continuous oak floor',outline,z-.025,z,OAK)
    # World-coordinate planks keep the same grain scale across the floor.
    m=OAK.copy();m.name='03b Oak boards';floor.data.materials.clear();floor.data.materials.append(m)
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=(1,1,1);l.new(tc.outputs['Object'],mp.inputs[0])
    brick=n.new('ShaderNodeTexBrick');brick.offset=.5;brick.offset_frequency=2
    brick.inputs['Scale'].default_value=1;brick.inputs['Brick Width'].default_value=1.4;brick.inputs['Row Height'].default_value=.19;brick.inputs['Mortar Size'].default_value=.002
    brick.inputs['Mortar Smooth'].default_value=.004
    brick.inputs['Color1'].default_value=(*rgb('BBA07B'),1);brick.inputs['Color2'].default_value=(*rgb('CBB493'),1);brick.inputs['Mortar'].default_value=(*rgb('826B51'),1)
    l.new(mp.outputs[0],brick.inputs['Vector'])
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3
    stretch=n.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(2,100,4);l.new(tc.outputs['Object'],stretch.inputs[0]);l.new(stretch.outputs[0],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.44,.34,.23,1);ramp.color_ramp.elements[1].color=(.88,.80,.66,1);l.new(noise.outputs['Fac'],ramp.inputs[0])
    mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.21;l.new(brick.outputs['Color'],mix.inputs[1]);l.new(ramp.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],p.inputs['Base Color'])
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.004;l.new(brick.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    return floor
