import bpy, bmesh, math, random, os, sys, time
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
V_=Vector
def link(o): sc.collection.objects.link(o); return o
def mobj(name,bm,m):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    return link(bpy.data.objects.new(name,me))
def ball(p,r,m,s=(1,1,1),sub=3):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=r)
    for v in bm.verts: v.co=V_((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))
    o=mobj('b',bm,m); o.location=p; return o
def mat(name,col,rough=.55,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Specular IOR Level'].default_value=spec; return m
def noisy(m,c1,c2,scale,bump=0,dist=.03,attr=None):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    if attr: src=nt.nodes.new('ShaderNodeAttribute'); src.attribute_name=attr; out=src.outputs['Vector']
    else: src=nt.nodes.new('ShaderNodeNewGeometry'); out=src.outputs['Position']
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=4; nt.links.new(out,t.inputs['Vector'])
    r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    e[0].position=.36; e[0].color=(*c2,1); e[1].position=.64; e[1].color=(*c1,1)
    nt.links.new(t.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=dist
        nt.links.new(t.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
muscle=noisy(mat('muscle',(.3,.04,.03),.42),(.48,.075,.05),(.16,.012,.012),1,.7,.035,attr='fib')
ivory=noisy(mat('ivory',(.8,.7,.5),.45),(.83,.74,.56),(.68,.55,.36),9,.2)
fat=noisy(mat('fat',(.9,.55,.12),.45),(.92,.6,.17),(.72,.36,.05),5,.6,.05)
dark=mat('dark',(.012,.006,.004),.45,.25)
lid=mat('lid',(.3,.04,.03),.5)
iris=mat('iris',(.035,.012,.004),.08)
lip=mat('lip',(.09,.02,.012),.6,.2)
hoof=noisy(mat('pad',(.2,.1,.06),.85),(.25,.13,.07),(.13,.065,.035),14,.5)
sand=noisy(mat('sand',(.7,.42,.17),.95,.1),(.74,.45,.18),(.58,.31,.11),.55,.3,.08)
hairm=mat('hair',(.33,.15,.045),.8,.1)

# ---------- body: one seamless mesh ----------
CH=[]   # (points+radii, y-squash)
def chain(pts,sy=1.0): CH.append(([(V_(p),r) for p,r in pts],sy))
chain([((-1.05,0,2.62),.55),((-.6,0,2.62),.66),((.15,0,2.48),.76),((.8,0,2.42),.78),((1.15,0,2.45),.55)],.78)
chain([((1.05,0,2.38),.52),((1.55,0,2.12),.37),((1.98,0,2.2),.27),((2.24,0,2.55),.215),((2.32,0,3.0),.18),((2.34,0,3.38),.19)],.85)
chain([((2.32,0,3.52),.25),((2.6,0,3.52),.235),((2.9,0,3.42),.17),((3.12,0,3.34),.15)],.82)
chain([((2.85,0,3.27),.1),((3.14,0,3.24),.075)],1.1)     # lower lip
for side in (-1,1):
    chain([((2.29,side*.15,3.69),.075),((2.2,side*.25,3.84),.06),((2.16,side*.28,3.9),.035)],.8)
for x,y,hind,dx in [(.85,.4,0,.12),(.85,-.4,0,-.18),(-.85,.4,1,-.1),(-.85,-.4,1,.2)]:
    k=(x+dx*.3+(-.18 if hind else .03),y,1.3); f=(x+dx,y,.2)
    if hind:
        chain([((x+.08,y*.55,2.65),.42),((x+.12,y*.85,2.22),.33),((x+.0,y,1.82),.17),(k,.105)],.75)
    else:
        chain([((x+.02,y*.55,2.55),.4),((x,y*.85,2.1),.27),((x+.01,y,1.75),.15),(k,.105)],.75)
    mid=V_(k).lerp(V_(f),.35)
    chain([(k,.12),(tuple(mid),.105),(tuple(V_(k).lerp(V_(f),.75)),.072),(f,.095)])
chain([((-1.55,0,2.62),.11),((-1.75,0,2.25),.055),((-1.8,0,1.75),.04),((-1.8,0,1.55),.085),((-1.79,0,1.4),.03)])
def blob_mesh():
    bm=bmesh.new()
    tmp=bmesh.new(); bmesh.ops.create_icosphere(tmp,subdivisions=2,radius=1); me=bpy.data.meshes.new('u'); tmp.to_mesh(me); tmp.free()
    base=[v.co.copy() for v in me.vertices]; faces=[tuple(p.vertices) for p in me.polygons]
    V=[];F=[]
    for pts,sy in CH:
        for (p,r),(q,s) in zip(pts,pts[1:]):
            n=max(2,int((q-p).length/(min(r,s)*.25))+1)
            for i in range(n+1):
                t=i/n; c=p.lerp(q,t); rr=r+(s-r)*t; o=len(V)
                V+= [c+V_((v.x*rr,v.y*rr*sy,v.z*rr)) for v in base]; F+=[tuple(o+i_ for i_ in f) for f in faces]
    me2=bpy.data.meshes.new('body'); me2.from_pydata(V,[],F); return me2
body=link(bpy.data.objects.new('body',blob_mesh()))
def apply(o,md):
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=md.name)
md=body.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.028; apply(body,md)
md=body.modifiers.new('s','SMOOTH'); md.factor=.6; md.iterations=8; apply(body,md)
me=body.data; me.materials.clear(); me.materials.append(muscle)
for p in me.polygons: p.use_smooth=True

# fibre coordinates that run along the nearest limb
segs=[(p,q,r,s,i) for i,(pts,_) in enumerate(CH) for (p,r),(q,s) in zip(pts,pts[1:])]
cum={}
S=[]
for p,q,r,s,i in segs:
    S.append((p,q,r,s,i,cum.get(i,0))); cum[i]=cum.get(i,0)+(q-p).length
fib=[]
for v in me.vertices:
    co=v.co; best=None
    for p,q,r,s,i,l0 in S:
        d=q-p; t=max(0,min(1,(co-p).dot(d)/d.length_squared)); off=co-(p+d*t); score=off.length-(r+(s-r)*t)
        if best is None or score<best[0]: best=(score,d.normalized(),off,l0+t*d.length,i,r+(s-r)*t)
    _,ax,off,al,i,rad=best
    e1=ax.orthogonal().normalized(); e1=(V_((0,1,0))-ax*ax.y).normalized(); e2=ax.cross(e1)
    a=math.atan2(off.dot(e2),off.dot(e1)); R=max(.12,rad)*24
    fib.append((math.cos(a)*R+i*7.3, math.sin(a)*R, al*1.7))
at=me.attributes.new('fib','FLOAT_VECTOR','POINT')
for i,f in enumerate(fib): at.data[i].vector=f
# leg length shape key
KMIN=.55; H=2.1
body.shape_key_add(name='base'); sk=body.shape_key_add(name='short'); sk.slider_min=-.6
for i,v in enumerate(me.vertices):
    z=v.co.z; sk.data[i].co=(v.co.x,v.co.y,z*KMIN if z<H else z-H*(1-KMIN))
tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(p.vertices) for p in me.polygons])
def surf(p,lift=.008):
    co,n,_,_=tree.find_nearest(V_(p)); return co+n*lift
def curve(pts,r,m,taper=False):
    c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.use_fill_caps=True
    s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,(bp,p) in enumerate(zip(s.points,pts)):
        bp.co=(*p,1)
        if taper: bp.radius=1-.75*i/(len(pts)-1)
    c.materials.append(m); return link(bpy.data.objects.new('c',c))
def onskin(ctrl,n=8,lift=.008):
    out=[]
    for a,b in zip(ctrl,ctrl[1:]):
        for i in range(n): out.append(surf(V_(a).lerp(V_(b),i/n),lift))
    out.append(surf(ctrl[-1],lift)); return out
G={'top':[]}
T_=G['top'].append
# face
for side in (-1,1):
    s0=surf((2.55,side*.4,3.6),0)
    e=s0+V_((0,-side*.035,0))
    T_(ball(e,.072,ivory)); T_(ball(e+V_((.012,side*.05,-.004)),.038,iris,(1,.55,1)))
    T_(curve([e+V_((.082*math.cos(a),side*.045,.066*math.sin(a))) for a in [math.radians(x) for x in range(5,180,17)]],.022,lid))
    T_(curve([e+V_((.082*math.cos(a),side*.045,.058*math.sin(a))) for a in [math.radians(x) for x in range(195,350,17)]],.014,lid))
    for i in range(16):
        u=i/15; p=e+V_((-.075+.155*u,side*.067,.04+.032*math.sin(u*math.pi)))
        tip=p+V_((.03+.06*u,side*.085,.005))
        o=curve([p,p.lerp(tip,.5)+V_((0,0,.022)),tip-V_((0,0,.008))],.0045,dark,True); o['lash']=side; T_(o)
    o=curve(onskin([(3.08,side*.2,3.36),(3.15,side*.17,3.41),(3.22,side*.1,3.39)],6,.006),.013,dark); o['slit']=1; T_(o)
T_(curve(onskin([(2.82,-.3,3.29),(3.0,-.25,3.26),(3.17,-.14,3.265),(3.3,0,3.29),(3.17,.14,3.265),(3.0,.25,3.26),(2.82,.3,3.29)],8,.004),.008,lip))
T_(curve([surf((3.28,0,z),.003) for z in (3.31,3.34,3.37)],.006,lip))
# hump
def humpmesh():
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=5,radius=1)
    for v in bm.verts:
        x,y,z=v.co; w=max(0,z)
        nz=noise.noise(v.co*2.3)*.04
        v.co=V_((-.12+x*.86*(1-.28*w), y*.5*(1-.34*w), 3.05+(z*.68 if z>0 else z*.3)+nz-.12*x*x))
    return mobj('hump',bm,fat)
G['hump']=[humpmesh()]
feet=[(.97,.4),(.67,-.4),(-.95,.4),(-.65,-.4)]
for n in range(4):
    G['leg%d'%n]=[]
    sd=1 if feet[n][1]>0 else -1
    fx,fy=feet[n]; parts=[]
    for t in (-1,1):
        parts.append(ball((fx+.1,fy+t*.085,.085),.15,hoof,(1.35,.72,.55),4))
        parts.append(ball((fx+.29,fy+t*.085,.075),.05,dark,(1,.9,.7)))
    parts.append(ball((fx,fy,.11),.15,hoof,(1.2,1.25,.75),4))
    G['pad%d'%n]=parts
# ---------- anatomy detail: muscle bundles + skeleton ----------
reds=[noisy(mat('m%d'%i,c,.38),tuple(min(1,v*1.25) for v in c),tuple(v*.5 for v in c),28,.4,.008) for i,c in enumerate([(.36,.035,.025),(.48,.07,.04),(.27,.022,.022)])]
tendon=noisy(mat('tendon',(.8,.68,.55),.35),(.85,.75,.62),(.6,.42,.34),22,.3,.006)
RAW=[]
def tube(pts,r,m,radii=None):
    o=curve(pts,r,m)
    o.data.bevel_resolution=2
    if radii:
        for p,k in zip(o.data.splines[0].points,radii): p.radius=k
    RAW.append(o); return o
def muscle_(a,b,width,side,bulge=.06,n=13,bow=(0,0,0)):
    a=V_(a); b=V_(b); ax=(b-a).normalized(); across=ax.cross(V_((0,side,0))).normalized()
    for j in range(n):
        w=(j/(n-1)-.5)*2; pts=[]; rad=[]
        for i in range(17):
            u=i/16; sw=math.sin(math.pi*u)**.7
            p=a.lerp(b,u)+across*w*width*(.12+.88*sw)+V_(bow)*math.sin(math.pi*u)
            p.y=side*1.6
            hit=tree.ray_cast(p,V_((0,-side,0)))[0] or tree.find_nearest(p)[0]
            nrm=tree.find_nearest(hit)[1]
            pts.append(hit+nrm*(.004+bulge*sw*max(0,1-w*w)))
            rad.append(.35+.65*sw)
        k=(j*7)%3
        tube(pts[2:15],.021,reds[k],rad[2:15])
        tube(pts[:3],.010,tendon); tube(pts[14:],.010,tendon)
def bone(pts,r,knob=1.7):
    pts=[V_(p) for p in pts]
    tube(pts,r,ivory,[1.25]+[.82]*(len(pts)-2)+[1.25])
    for p in (pts[0],pts[-1]): RAW.append(ball(p,r*knob,ivory,(1.15,.8,1)))
def on(x,z,side,lift):
    hit=tree.ray_cast(V_((x,side*2,z)),V_((0,-side,0)))[0]
    if not hit: hit=tree.find_nearest(V_((x,side*.3,z)))[0]
    return hit+tree.find_nearest(hit)[1]*lift
for side in (-1,1):
    S=side
    # neck muscles, chest, shoulder, flank, belly, rump, thigh
    path=[V_(p) for p in ((1.35,0,2.4),(1.7,0,2.14),(2.02,0,2.25),(2.23,0,2.56),(2.31,0,3.0),(2.33,0,3.36))]
    for dx_,n_ in ((-.085,6),(.085,5)):
        for j in range(n_):
            w=(j/(n_-1)-.5)*.09; pts=[]; rad=[]
            for i in range(26):
                u=i/25*(len(path)-1); k_=min(int(u),len(path)-2); p=path[k_].lerp(path[k_+1],u-k_)
                ax=(path[k_+1]-path[k_]).normalized(); ac=V_((-ax.z,0,ax.x))
                q=p+ac*-(dx_+w)*(.4+.6*math.sin(math.pi*i/25)**.5)
                hit=tree.ray_cast(V_((q.x,S*.7,q.z)),V_((0,-S,0)))[0] or surf((q.x,S*.2,q.z),0)
                pts.append(hit+V_((0,S*.018,0))); rad.append(.35+.65*math.sin(math.pi*i/25)**.6)
            tube(pts[2:24],.019,reds[j%3],rad[2:24]); tube(pts[:3],.009,tendon); tube(pts[23:],.009,tendon)
    muscle_((.95,0,3.0),(1.35,0,1.95),.2,S,.07,13)
    muscle_((.45,0,3.02),(.95,0,2.0),.2,S,.09,13)
    muscle_((1.3,0,2.35),(1.9,0,2.22),.16,S,.04,10)
    muscle_((-.95,0,3.1),(-1.3,0,2.1),.24,S,.07,15)
    muscle_((-.65,0,3.05),(-.75,0,1.95),.2,S,.09,13)
    muscle_((.55,0,1.95),(-.6,0,2.05),.13,S,.03,9)
    for x,hind,dx in [(.85,0,.12 if S>0 else -.18),(-.85,1,-.1 if S>0 else .2)]:
        kx=x+dx*.3+(-.18 if hind else .03)
        muscle_((x+.05,0,2.25),(kx,0,1.38),.11,S,.045,9)
        muscle_((kx,0,1.22),(x+dx*.8,0,.5),.045,S,.02,5)
    # ribs, lifted clear of the muscle
    for i in range(8):
        x=-.52+i*.155; pts=[]
        for j in range(18):
            u=j/17; pts.append(on(x+.08-.22*u*u,3.0-1.02*u,S,.045+.02*math.sin(math.pi*u)))
        for _ in range(5): pts=[pts[0]]+[(pts[j-1]+pts[j]*2+pts[j+1])/4 for j in range(1,17)]+[pts[-1]]
        tube(pts,.03,ivory,[.6+.55*math.sin(math.pi*(j/17)*.85+.15) for j in range(18)])
    tube([on(-.55+i*.1,2.0+.006*i,S,.075) for i in range(12)],.04,ivory)   # sternum line
    # shoulder blade
    tri=[(.35,3.0),(.85,3.05),(1.05,2.25)]
    for k in range(9):
        u=k/8; top_=(tri[0][0]+(tri[1][0]-tri[0][0])*u, tri[0][1]+(tri[1][1]-tri[0][1])*u)
        tube([on(top_[0]+(tri[2][0]-top_[0])*v/8, top_[1]+(tri[2][1]-top_[1])*v/8,S,.115) for v in range(9)],.03,ivory)
    bone([on(1.05,2.25,S,.12),on(.9,1.92,S,.12)],.055)
    # pelvis
    for tx,tz in [(-.8,3.05),(-.92,3.0),(-1.04,2.93),(-1.14,2.83)]:
        tube([on(tx+(-1.02-tx)*v/7,tz+(2.45-tz)*v/7,S,.115) for v in range(8)],.038,ivory)
    bone([on(-1.02,2.45,S,.12),on(-.78,2.05,S,.11)],.05)
    # leg bones
    for x,hind,dx in [(.85,0,.12 if S>0 else -.18),(-.85,1,-.1 if S>0 else .2)]:
        y=S*.4; kx=x+dx*.3+(-.18 if hind else .03); f=V_((x+dx,y,.2)); k=V_((kx,y,1.3))
        def front(p): return on(p[0]+(.03 if not hind else 0),p[2],S,.028)
        bone([front((x+.06,y,1.95)),front(V_((x+.03,y,1.72)).lerp(k,.5)),front(k+V_((0,0,.1)))],.036)
        bone([front(k.lerp(f,.08)),front(k.lerp(f,.5)),front(k.lerp(f,.9))],.032)
        RAW.append(ball(front(k),.075,ivory,(1,.85,1.2)))
    # skull: jaw bone, cheek plate, brow, nasal plate
    def strip(path,r,taper,m=ivory):
        pts=[]
        for (x0,z0),(x1,z1) in zip(path,path[1:]):
            for q in range(6): pts.append(on(x0+(x1-x0)*q/6,z0+(z1-z0)*q/6,S,.004))
        pts.append(on(path[-1][0],path[-1][1],S,.004))
        for _ in range(4): pts=[pts[0]]+[(pts[q-1]+pts[q]*2+pts[q+1])/4 for q in range(1,len(pts)-1)]+[pts[-1]]
        tube(pts,r,m,[taper(q/(len(pts)-1)) for q in range(len(pts))])
    strip([(2.3,3.46),(2.4,3.34),(2.62,3.33),(2.85,3.28),(3.02,3.22)],.042,lambda u:1.15-.8*u)
    for k in range(5):
        strip([(2.33,3.5-.012*k),(2.5,3.49-.022*k),(2.68,3.47-.024*k)],.011,lambda u:.5+.7*math.sin(math.pi*u),reds[k%3])
        strip([(2.66,3.66-.022*k),(2.85,3.55-.022*k),(3.04-.02*k,3.46-.022*k)],.011,lambda u:1.1-.7*u,reds[k%3])
    e=surf((2.55,S*.4,3.6),0)
    strip([(e.x-.12,e.z+.02),(e.x-.07,e.z+.1),(e.x+.03,e.z+.12),(e.x+.12,e.z+.06)],.024,lambda u:.45+.6*math.sin(math.pi*u))
# spine and neck vertebrae
def top_(x):
    hit=tree.ray_cast(V_((x,0,6)),V_((0,0,-1)))[0]; return hit
for i in range(22):
    p=top_(-1.3+i*.115)
    if p:
        RAW.append(ball(p+V_((0,0,.012)),.05,ivory,(.95,.8,.75)))
        if not -.75<p.x<.5: tube([p,p+V_((-.04,0,.1))],.018,ivory)
for side in (-1,1):
    path=[(1.45,2.2),(1.75,2.24),(2.02,2.42),(2.19,2.66),(2.27,2.92),(2.31,3.18),(2.33,3.4)]
    for (x0,z0),(x1,z1) in zip(path,path[1:]):
        a=on(x0+(x1-x0)*.1,z0+(z1-z0)*.1,side,.035); b=on(x0+(x1-x0)*.8,z0+(z1-z0)*.8,side,.035)
        bone([a,a.lerp(b,.5),b],.033,1.25)
        tube([a.lerp(b,.5),a.lerp(b,.3)+V_((-.07,0,.02))],.016,ivory)
# turn everything into meshes that stretch with the legs
def stretchable(o):
    bpy.context.view_layer.update()
    me_=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me_.transform(o.matrix_world)
    for p in me_.polygons: p.use_smooth=True
    n=link(bpy.data.objects.new('d',me_)); bpy.data.objects.remove(o)
    n.shape_key_add(name='base'); k=n.shape_key_add(name='short'); k.slider_min=-.6
    co=[v.co.copy() for v in me_.vertices]
    for i,c_ in enumerate(co): k.data[i].co=(c_.x,c_.y,c_.z*KMIN if c_.z<H else c_.z-H*(1-KMIN))
    return n,k,sum(c_.x for c_ in co)/len(co)
# merge small parts into x-slices per material so it stays fast
bpy.context.view_layer.update()
groups={}
for o in RAW:
    dg=bpy.context.evaluated_depsgraph_get()
    m_=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); m_.transform(o.matrix_world)
    x=sum(v.co.x for v in m_.vertices)/max(1,len(m_.vertices))
    key=(o.data.materials[0].name,int((x+3)/.6))
    groups.setdefault(key,[]).append(m_); bpy.data.objects.remove(o)
DET=[]
for (mname,sl),parts in groups.items():
    bm=bmesh.new()
    for m_ in parts: bm.from_mesh(m_)
    o=mobj('g',bm,bpy.data.materials[mname])
    DET.append(stretchable(o))
# fur (appears with the skin), sliced along x so it can sweep
me.calc_loop_triangles()
tris=[t for t in me.loop_triangles]; areas=[t.area for t in tris]
fur={}
for t in random.choices(tris,weights=areas,k=14000):
    a,b,c_=[me.vertices[i].co for i in t.vertices]; u,v=random.random(),random.random()
    if u+v>1: u,v=1-u,1-v
    p=a+(b-a)*u+(c_-a)*v; n=t.normal
    if p.x>2.45 and p.z>3.0 or p.z<.45: continue
    long_=(p.x>1.3 and p.z<2.45) or (p.x<-1.6)
    d=(n*.55+V_((-.25,0,-.8))).normalized()*(random.uniform(.09,.17) if long_ else random.uniform(.025,.05))
    fur.setdefault(int((p.x+2)/.9),[]).append([p,p+d*.55+n*.008,p+d])
hm=G['hump'][0].data; hm.calc_loop_triangles(); piv=V_((-.12,0,2.95))
for t in random.choices(list(hm.loop_triangles),weights=[t.area for t in hm.loop_triangles],k=2600):
    a,b,c_=[hm.vertices[i].co for i in t.vertices]; u,v=random.random(),random.random()
    if u+v>1: u,v=1-u,1-v
    p=a+(b-a)*u+(c_-a)*v
    if p.z<3.02: continue
    q=piv+V_(((p.x-piv.x)*1.02,(p.y-piv.y)*1.07,(p.z-piv.z))); n=t.normal
    d=(n*.55+V_((-.25,0,-.8))).normalized()*random.uniform(.03,.08)
    fur.setdefault(int((q.x+2)/.9),[]).append([q,q+d*.55+n*.008,q+d])
FUR=[]
for key,strands in fur.items():
    c=bpy.data.curves.new('f','CURVE'); c.dimensions='3D'; c.bevel_depth=.0035; c.bevel_resolution=0
    for st in strands:
        s=c.splines.new('POLY'); s.points.add(2)
        for i,p in enumerate(st): s.points[i].co=(*p,1); s.points[i].radius=1-.4*i
    c.materials.append(hairm); o=link(bpy.data.objects.new('fur',c)); o.hide_render=True; FUR.append((o,key*.9-2+.45))
# ---------- world ----------
def h(x,y):
    d=max(0,math.hypot(x,y)-5.5)
    return min(1,d/12)*(1.7*math.sin(x*.16+1)*math.cos(y*.12)+.9*math.sin((x+y)*.3)+1.2)+(.075*abs(math.sin((x*.8+y*.6)*6.5+2.6*noise.noise(V_((x*.45,y*.45,0)))))**.6-.048)*(.6+.8*noise.noise(V_((x*.2,y*.2,3))))+.012*noise.noise(V_((x*3,y*3,1)))
N=640; SZ=160
def warp(i): u=2*i/N-1; return SZ/2*math.copysign(abs(u)**1.9,u)
V=[(warp(i),warp(j),h(warp(i),warp(j))-.012) for i in range(N+1) for j in range(N+1)]
F=[(a,a+N+1,a+N+2,a+1) for a in (i*(N+1)+j for i in range(N) for j in range(N))]
g=bpy.data.meshes.new('g'); g.from_pydata(V,[],F); g.materials.append(sand)
_n=sand.node_tree; _b=_n.nodes['Principled BSDF']
_g=_n.nodes.new('ShaderNodeNewGeometry'); _t=_n.nodes.new('ShaderNodeTexNoise'); _t.inputs['Scale'].default_value=34; _t.inputs['Detail'].default_value=3; _n.links.new(_g.outputs['Position'],_t.inputs['Vector'])
_bp=_n.nodes.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value=.55; _bp.inputs['Distance'].default_value=.02; _n.links.new(_t.outputs['Fac'],_bp.inputs['Height'])
for _x in [x_ for x_ in _n.nodes if x_.type=='BUMP' and x_!=_bp]: _n.links.new(_x.outputs['Normal'],_bp.inputs['Normal'])
_n.links.new(_bp.outputs['Normal'],_b.inputs['Normal'])
_src=_b.inputs['Base Color'].links[0].from_socket
_r=_n.nodes.new('ShaderNodeMapRange'); _r.inputs['From Min'].default_value=.35; _r.inputs['From Max'].default_value=.65; _r.inputs['To Min'].default_value=.72; _r.inputs['To Max'].default_value=1.18; _n.links.new(_t.outputs['Fac'],_r.inputs['Value'])
_mu=_n.nodes.new('ShaderNodeVectorMath'); _mu.operation='SCALE'; _n.links.new(_src,_mu.inputs[0]); _n.links.new(_r.outputs['Result'],_mu.inputs['Scale']); _n.links.new(_mu.outputs[0],_b.inputs['Base Color'])
for p in g.polygons: p.use_smooth=True
link(bpy.data.objects.new('ground',g))
rockm=noisy(mat('rock',(.3,.18,.1),.9,.2),(.42,.26,.14),(.18,.11,.07),18,.8,.02)
twig=mat('twig',(.16,.1,.045),.9,.1)
def rock(p,r):
    o=ball(p,r,rockm,(random.uniform(.9,1.6),random.uniform(.8,1.2),random.uniform(.5,.8)),3)
    for v in o.data.vertices: v.co*=1+.35*noise.noise(v.co*(2.2/r)+o.location)
    o.rotation_euler.z=random.uniform(0,6)
def clear(x,y): return not (-2.4<x<3.2 and -1<y<1)
for _ in range(650):
    x=random.uniform(-9,9); y=random.uniform(-11,9); rock((x,y,h(x,y)-.012),random.choice([.012,.018,.025])*random.uniform(.7,1.4))
for _ in range(45):
    x=random.uniform(-10,10); y=random.uniform(-9,12)
    if clear(x,y): rock((x,y,h(x,y)),random.uniform(.06,.17))
for x,y in [(-3.6,1.5),(-2.6,4),(4.6,3.5),(1.2,6),(-6,-1),(6.5,7),(-1.5,9),(3.9,-.3),(-3.4,-3.2)]:
    for _ in range(45):
        p=V_((x+random.uniform(-.12,.12),y+random.uniform(-.12,.12),h(x,y))); d=V_((random.uniform(-1,1),random.uniform(-1,1),random.uniform(.4,1.6))).normalized()*random.uniform(.2,.6)
        m1=p+d*.55+V_((random.uniform(-.08,.08),random.uniform(-.08,.08),0))
        curve([p,m1,p+d],.008,twig,True); curve([m1,m1+d*.3+V_((random.uniform(-.15,.15),random.uniform(-.15,.15),.05))],.004,twig,True)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'],sx.inputs[0]); nt.links.new(sx.outputs['Z'],r.inputs[0])
E=r.color_ramp.elements; E[0].position=0; E[0].color=(.82,.66,.48,1); E[1].position=.24; E[1].color=(.03,.17,.62,1)
em=r.color_ramp.elements.new(.08); em.color=(.36,.5,.75,1)
mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3); nt.links.new(tc.outputs['Generated'],mp.inputs[0])
no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=5; no.inputs['Detail'].default_value=12; no.inputs['Roughness'].default_value=.66; nt.links.new(mp.outputs[0],no.inputs[0])
cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.5; cr.color_ramp.elements[1].position=.7
nt.links.new(no.outputs['Fac'],cr.inputs[0])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'
nt.links.new(cr.outputs[0],mx.inputs[0]); nt.links.new(r.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(1,.95,.9,1)
nt.links.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.65
su=bpy.data.lights.new('s','SUN'); su.energy=4.6; su.color=(1,.9,.76); su.angle=.025
o=link(bpy.data.objects.new('s',su)); o.rotation_euler=(math.radians(52),math.radians(24),math.radians(28))
cam=bpy.data.cameras.new('c'); c=link(bpy.data.objects.new('c',cam)); sc.camera=c

LINES=[(0, 3.58), (3.98, 7.24), (7.77, 10.41), (10.87, 12.86), (13.35, 16.34), (16.79, 18.66), (19.08, 20.93), (21.38, 23.36), (23.87, 25.96), (26.55, 28.46), (28.93, 31.55), (32.16, 33.76), (34.35, 36.38), (36.86, 39.22), (39.73, 41.89), (42.44, 45.29), (45.92, 47.32), (48.21, 48.56), (49.35, 50.21)]

import os, sys, time
OUT=os.path.dirname(os.path.abspath(__file__))
def empty(p,objs):
    e=bpy.data.objects.new('e',None); sc.collection.objects.link(e); e.location=p
    for o in objs: o.parent=e; o.matrix_parent_inverse=Matrix.Translation(-Vector(p))
    return e
lash=[o for o in G['top'] if 'lash' in o]
slit=[o for o in G['top'] if 'slit' in o]
top=empty((0,0,0),[o for o in G['top'] if o not in lash+slit])
eyes=[V_(surf((2.55,s_*.4,3.6),0)) for s_ in (-1,1)]
lashes=[empty(tuple(eyes[n]),[o for o in lash if o['lash']==s_]) for n,s_ in enumerate((-1,1))]
slits=empty((0,0,0),slit); hump=empty((-.12,0,2.95),G['hump'])
for e in lashes+[slits,hump]:
    p=e.location.copy(); e.parent=top; e.matrix_parent_inverse=Matrix.Identity(4); e.location=p
legs=[empty((x,y,0),G['leg%d'%i]) for i,(x,y) in enumerate(feet)]
pads=[empty((x,y,0),G['pad%d'%i]) for i,(x,y) in enumerate(feet)]
holes=[]
for side in (-1,1):
    p=surf((3.16,side*.18,3.39),-.012)
    h_=ball(p,.04,dark,(1.3,.55,.8)); h_.parent=top; holes.append(h_)

skinv=[]
def sweepable(m,c1,c2):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']; lk=b.inputs['Base Color'].links
    if lk: src=lk[0].from_socket; nt.links.remove(lk[0])
    else: src=None
    geo=nt.nodes.new('ShaderNodeNewGeometry'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'],sx.inputs[0])
    gt=nt.nodes.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; nt.links.new(sx.outputs['X'],gt.inputs[0]); gt.inputs[1].default_value=99
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=2.2; t.inputs['Detail'].default_value=8; nt.links.new(geo.outputs['Position'],t.inputs['Vector'])
    r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.35; e[0].color=(*c2,1); e[1].position=.68; e[1].color=(*c1,1)
    nt.links.new(t.outputs['Fac'],r.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(gt.outputs[0],mx.inputs[0])
    if src: nt.links.new(src,mx.inputs[6])
    else: mx.inputs[6].default_value=b.inputs['Base Color'].default_value
    nt.links.new(r.outputs[0],mx.inputs[7]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    ro=nt.nodes.new('ShaderNodeMix'); nt.links.new(gt.outputs[0],ro.inputs[0]); ro.inputs[2].default_value=b.inputs['Roughness'].default_value; ro.inputs[3].default_value=.92
    nt.links.new(ro.outputs[0],b.inputs['Roughness'])
    for bp in [n for n in nt.nodes if n.type=='BUMP']:
        st=nt.nodes.new('ShaderNodeMix'); nt.links.new(gt.outputs[0],st.inputs[0]); st.inputs[2].default_value=bp.inputs['Strength'].default_value; st.inputs[3].default_value=.05
        nt.links.new(st.outputs[0],bp.inputs['Strength'])
    skinv.append(gt.inputs[1])
for m in (muscle,fat,lid): sweepable(m,(.56,.29,.09),(.36,.16,.045))
bpy.context.view_layer.update()
bones=[(o,sum((o.matrix_world@V_(v)).x for v in o.bound_box)/8) for o in sc.collection.objects
       if o.type in ('MESH','CURVE') and o.data.materials and o.data.materials[0]==ivory and max(o.dimensions)>0 and o.matrix_world.translation.x<2.4]

def pmat(name,col,em=0):
    m=mat(name,col,.8); b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=em; return m
grain=pmat('grain',(.85,.55,.22),.15); vapor=pmat('vapor',(.45,.75,1),1.2)
base=ball((0,0,0),.022,grain,sub=2); me_s=base.data; me_v=me_s.copy(); me_v.materials[0]=vapor
bpy.data.objects.remove(base)
P=[]
for i in range(220):
    o=bpy.data.objects.new('p',me_s); sc.collection.objects.link(o); o.hide_render=True
    P.append((o,random.random(),random.random(),random.random(),random.random()))

def ease(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def pop(x):
    x=min(1,max(0,x)); return 1+2.7*(x-1)**3+1.7*(x-1)**2
NOSE=Vector((3.3,0,3.39))
SHOTS=[ # camera position, target, lens
 ((9.6,-12.2,2.6),(.75,0,2.1),66), ((9.4,-12,2.2),(.7,0,2.3),62), ((5.2,-6.2,.9),(.4,0,.6),60),
 ((3.6,-5.4,1.3),(.6,0,.3),62), ((8.6,-6.5,3.5),(2.3,0,3.3),62), ((5.0,-2.9,3.75),(2.6,0,3.55),85),
 ((6.0,-2.6,3.4),(2.9,0,3.4),75), ((6.3,-3.2,3.45),(2.95,0,3.4),95), ((10,-10,3.4),(.7,0,2.4),66),
 ((2.5,-10,4.6),(-.2,0,3.2),72), ((-3.2,-8.4,4.4),(-.2,0,3.2),75), ((7.5,-7,3.0),(1.8,0,3.0),66),
 ((11,-9,3.0),(.7,0,2.3),62), ((8,-12.5,4.2),(.6,0,2.3),66), ((7.2,-3.4,3.5),(3.3,0,3.35),72),
 ((5.6,-3.0,3.6),(3.0,0,3.4),72), ((9.6,-12.2,2.6),(.75,0,2.4),66), ((6.6,-5,3.5),(2.4,0,3.35),70),
 ((10.5,-13.5,3.4),(.7,0,2.5),66)]
END=LINES[-1][1]+2.3
FPS=30

def update(t):
    i=max(k for k,(a,b) in enumerate(LINES) if t>=a or k==0)
    since=lambda k,d=.6: (t-LINES[k][0])/d
    # legs grow, sink, then broad pads lift the body
    k=.55+.45*pop(since(1,1.1)); dz=H*(k-1)
    sink=.24*ease(since(2,1.2))*(1-ease(since(3,.8)))
    bob=.018*math.sin(t*4.2)
    droop=-.12*ease(since(8,.8))*(1-ease(since(9,.8)))
    top.location.z=dz-sink
    body.location.z=-sink; sk.value=(1-k)/(1-KMIN)
    for o,k_,x0 in DET: o.location.z=-sink; k_.value=sk.value
    for o,x0 in FUR: o.location.z=top.location.z-dz-sink*0; o.hide_render=True
    for e in legs: e.scale.z=k; e.location.z=-sink
    for e in pads:
        w=.42+.58*pop(since(3,.7)); e.scale=(w,w,.7+.3*ease(since(3))); e.location.z=-sink
    for e in lashes:
        v=pop(since(5,.9)); e.scale=(v,v,v) if t>=LINES[5][0] else (.001,)*3
    closed=t>=LINES[7][0]+.7
    for h_ in holes: h_.hide_render=closed
    for o in slit: o.hide_render=not closed
    v=pop(since(9,1.0)) if t>=LINES[9][0] else .001
    if i==10: v*=1+.07*abs(math.sin((t-LINES[10][0])*6))
    skin_=t>=LINES[16][0]+.6
    hump.scale=(v*1.02,v*1.07,v) if skin_ else (v,v,v)
    # heat
    hot=ease(since(12,1))*(1-ease(since(14,1)))
    su.color=(1,.92-.37*hot,.8-.58*hot); su.energy=4+1.8*hot
    # skin reveal
    thr=4.2-7.0*ease(since(16,1.3)) if t>=LINES[16][0] else 99
    for s_ in skinv: s_.default_value=thr
    for o,x in bones: o.hide_render=x>thr
    for o,k_,x0 in DET: o.hide_render=x0>thr
    for o,x0 in FUR: o.location.z=-sink; o.hide_render=not (x0>thr)
    # particles: blowing sand / sand at nose / breath
    head=Vector((0,0,dz-sink))
    for n,(o,a,b,c_,d) in enumerate(P):
        show=False; o.data=me_s; sz=.5+d
        if i in (4,5,6,7):
            tt=(t*(.55+.3*d)+a)%1
            p=Vector((7-9*tt,-1.6+3.2*b,2.6+2.0*c_+.15*math.sin(9*tt+n)))
            if i in (6,7) and n%2:
                p=(NOSE+Vector((1.6,(b-.5)*1.4,(c_-.5)*.9))).lerp(NOSE,tt)
                if closed: p=NOSE+Vector((.1+tt*.9,(b-.5)*(.3+tt),(c_-.5)*.4-tt*.8))
                sz*=.6
            show=True; p=p+Vector((0,0,head.z))
        elif i in (14,15) and n<70:
            tt=(t*.7+a)%1; o.data=me_v
            if i==15 and n%2: p=(NOSE+Vector((1.3,(b-.5)*1.1,.5+(c_-.5)*.6))).lerp(NOSE,tt); sz*=1-tt*.5
            else: p=NOSE+Vector((tt*1.4,(b-.5)*tt*1.2,tt*.7+(c_-.5)*tt*.6))
            show=True; p=p+head
        o.hide_render=not show
        if show: o.location=p; o.scale=(sz*.45,)*3
    # camera: cut on each line, never fully still
    a,b=LINES[i]; nxt=LINES[i+1][0] if i+1<len(LINES) else END
    u=(t-a)/(nxt-a)
    pos,tgt,lens=SHOTS[i]; tgt=Vector(tgt); pos=Vector(pos)
    d=pos-tgt; d.rotate(Matrix.Rotation(math.radians(-4+8*u),3,'Z'))
    c.location=tgt+d*(1.04-.09*ease(u)); cam.lens=lens
    c.rotation_euler=(tgt-c.location).to_track_quat('-Z','Y').to_euler()

ENGINE=os.environ.get('CAMEL_ENGINE','BLENDER_EEVEE')
sc.render.engine=ENGINE
if ENGINE=='CYCLES': sc.cycles.samples=4
else: sc.eevee.taa_render_samples=32
sc.view_settings.view_transform='Standard'
sc.render.resolution_x,sc.render.resolution_y=1080,1920
sc.render.resolution_percentage=int(os.environ.get('CAMEL_PERCENT','100'))
N=int(END*FPS)
def render(path,t):
    update(t); tmp=path+'.tmp.png'; sc.render.filepath=tmp
    bpy.ops.render.render(write_still=True); os.replace(tmp,path)

mode=sys.argv[-1]
if mode=='preview':
    d=os.path.join(OUT,'preview'); os.makedirs(d,exist_ok=True)
    sc.render.resolution_percentage=min(50,sc.render.resolution_percentage)
    for i,(a,b) in enumerate(LINES): render(os.path.join(d,'shot_%02d.png'%(i+1)),a+min(1.4,(b-a)*.85))
else:
    d=os.path.join(OUT,'frames'); os.makedirs(d,exist_ok=True)
    limit=int(os.environ.get('CAMEL_FRAMES',str(N)))
    t0=time.time(); done=0
    for f in range(limit):
        p=os.path.join(d,'f_%05d.png'%f)
        if os.path.exists(p): continue
        render(p,f/FPS); done+=1
        if done%30==0: print('=== %d / %d  (about %d min left)'%(f+1,N,(time.time()-t0)/done*(limit-f-1)/60),flush=True)
    # join frames + voice into one mp4
    v=bpy.data.scenes.new('video'); v.render.fps=FPS; v.frame_start=1; v.frame_end=limit
    v.render.resolution_x,v.render.resolution_y=1080,1920
    v.render.resolution_percentage=sc.render.resolution_percentage
    v.view_settings.view_transform='Standard'
    se=v.sequence_editor_create()
    img=se.strips.new_image('img',os.path.join(d,'f_00000.png'),1,1)
    for f in range(1,limit): img.elements.append('f_%05d.png'%f)
    se.strips.new_sound('voice',os.path.join(OUT,'voice.mp3'),2,1)
    v.render.image_settings.media_type='VIDEO'; v.render.image_settings.file_format='FFMPEG'
    ff=v.render.ffmpeg; ff.format='MPEG4'; ff.codec='H264'; ff.constant_rate_factor='HIGH'; ff.audio_codec='AAC'; ff.audio_bitrate=192
    v.render.filepath=os.path.join(OUT,'camel.mp4')
    bpy.ops.render.render(animation=True,scene=v.name)
    print('DONE:',v.render.filepath)
