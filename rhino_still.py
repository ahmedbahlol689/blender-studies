import bpy, bmesh, math, random, os, sys, time
from mathutils import Vector as V, Matrix, noise
from mathutils.bvhtree import BVHTree
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
OUT=os.path.dirname(os.path.abspath(__file__))
def link(o): sc.collection.objects.link(o); return o
def mesh(name,verts,faces,m,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces)
    if m: me.materials.append(m)
    for p in me.polygons: p.use_smooth=smooth
    return link(bpy.data.objects.new(name,me))
def mat(name,col,rough=.5,spec=.5,emit=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    if emit:
        b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    return m
def ramp(nt,stops):
    r=nt.nodes.new('ShaderNodeValToRGB'); E=r.color_ramp.elements
    E[0].position=stops[0][0]; E[0].color=(*stops[0][1],1); E[1].position=stops[-1][0]; E[1].color=(*stops[-1][1],1)
    for p,c in stops[1:-1]: e=E.new(p); e.color=(*c,1)
    return r
def noisy(m,c1,c2,scale,bump=0,dist=.02,vec=None):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']
    if vec: a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name=vec; out=a.outputs['Vector']
    else: a=nt.nodes.new('ShaderNodeNewGeometry'); out=a.outputs['Position']
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=4; nt.links.new(out,t.inputs['Vector'])
    r=ramp(nt,[(.35,c2),(.65,c1)]); nt.links.new(t.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=dist
        nt.links.new(t.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m

# muscle: tendon-white at both ends, fine striations along the belly
def muscle_mat(name,red,dark_):
    m=mat(name,red,.3,.6); nt=m.node_tree; b=nt.nodes['Principled BSDF']
    a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='st'
    sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(a.outputs['Vector'],sx.inputs[0])
    mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.6,14,1); nt.links.new(a.outputs['Vector'],mp.inputs[0])
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=1; t.inputs['Detail'].default_value=3; nt.links.new(mp.outputs[0],t.inputs[0])
    r=ramp(nt,[(.38,dark_),(.62,red)]); nt.links.new(t.outputs['Fac'],r.inputs[0])
    white=(.8,.7,.6)
    u=nt.nodes.new('ShaderNodeMath'); u.operation='ADD'; nt.links.new(sx.outputs['X'],u.inputs[0])
    jit=nt.nodes.new('ShaderNodeMath'); jit.operation='MULTIPLY_ADD'; nt.links.new(t.outputs['Fac'],jit.inputs[0]); jit.inputs[1].default_value=.22; jit.inputs[2].default_value=-.11; nt.links.new(jit.outputs[0],u.inputs[1])
    mask=ramp(nt,[(.07,(1,1,1)),(.17,(0,0,0)),(.83,(0,0,0)),(.93,(1,1,1))]); nt.links.new(u.outputs[0],mask.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(mask.outputs[0],mx.inputs[0]); nt.links.new(r.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(*white,1)
    nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.015
    nt.links.new(t.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
MUS=[muscle_mat('m%d'%i,*c) for i,c in enumerate([((.55,.05,.025),(.3,.018,.01)),((.42,.028,.016),(.22,.01,.007)),((.68,.09,.035),(.4,.03,.012))])]
under=noisy(mat('under',(.25,.02,.012),.45),(.3,.03,.018),(.12,.008,.006),5,.5)
bone=noisy(mat('bone',(.72,.62,.45),.45,.4),(.78,.69,.52),(.5,.39,.24),7,.45,.025)
tendon=noisy(mat('tendon',(.75,.65,.55),.3),(.82,.72,.62),(.55,.4,.32),14,.3)
horn=noisy(mat('horn',(.4,.27,.14),.35),(.62,.46,.27),(.2,.12,.06),9,.5)
iris=mat('iris',(.02,.006,.002),.04); white=mat('white',(.7,.6,.5),.2)

# ---------- base body ----------
CH=[]
def chain(pts,sy=1.0): CH.append(([(V(p),r) for p,r in pts],sy))
chain([((-1.55,0,1.75),.62),((-.9,0,1.72),.82),((0,0,1.6),.9),((.75,0,1.8),.92),((1.15,0,1.85),.7)],.82)
chain([((1.0,0,1.75),.72),((1.65,0,1.55),.5),((2.05,0,1.42),.42)],.85)
chain([((2.05,0,1.5),.43),((2.45,0,1.25),.37),((2.82,0,.98),.29),((3.02,0,.9),.26)],.8)
for s in (-1,1):
    chain([((1.95,s*.25,1.85),.13),((1.82,s*.4,2.18),.12),((1.78,s*.45,2.36),.05)],.7)
LEGS=[(1.0,.52,0,.18),(1.0,-.52,0,-.12),(-1.15,.52,1,-.14),(-1.15,-.52,1,.2)]
for x,y,hind,dx in LEGS:
    f=V((x+dx,y,.2))
    if hind: chain([((x+.1,y*.7,1.75),.6),((x+.2,y,1.25),.4),((x-.05,y,.8),.26),((x+dx*.8,y,.45),.22),((f.x,y,.2),.25)],.85)
    else: chain([((x,y*.7,1.65),.55),((x-.05,y,1.15),.36),((x+dx*.4,y,.75),.25),((x+dx*.8,y,.45),.22),((f.x,y,.2),.25)],.85)
chain([((-2.05,0,1.95),.12),((-2.3,0,1.5),.06),((-2.35,0,1.05),.045),((-2.35,0,.85),.09)])
tmp=bmesh.new(); bmesh.ops.create_icosphere(tmp,subdivisions=2,radius=1); tmp.verts.ensure_lookup_table(); tmp.verts.index_update(); tmp.faces.ensure_lookup_table()
base=[v.co.copy() for v in tmp.verts]; faces=[[v.index for v in f.verts] for f in tmp.faces]; tmp.free()
VV=[];FF=[]
for pts,sy in CH:
    for (p,r),(q,s) in zip(pts,pts[1:]):
        n=max(2,int((q-p).length/(min(r,s)*.22))+1)
        for i in range(n+1):
            t=i/n; c=p.lerp(q,t); rr=r+(s-r)*t; o=len(VV)
            VV+=[c+V((v.x*rr,v.y*rr*sy,v.z*rr)) for v in base]; FF+=[[o+k for k in f] for f in faces]
body=mesh('body',VV,FF,under)
md=body.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.035
bpy.context.view_layer.objects.active=body; bpy.ops.object.modifier_apply(modifier=md.name)
md=body.modifiers.new('s','SMOOTH'); md.factor=.6; md.iterations=8; bpy.ops.object.modifier_apply(modifier=md.name)
for p in body.data.polygons: p.use_smooth=True
tree=BVHTree.FromPolygons([v.co.copy() for v in body.data.vertices],[list(p.vertices) for p in body.data.polygons])

def on(x,z,s,lift=0):
    hit=tree.ray_cast(V((x,s*3,z)),V((0,-s,0)))[0]
    if hit is None: hit=tree.find_nearest(V((x,s*.3,z)))[0]
    return hit+tree.find_nearest(hit)[1]*lift
def spline(c,n):
    out=[]
    for i in range(n):
        u=i/(n-1)*(len(c)-1); k=min(int(u),len(c)-2); t=u-k
        p0=c[max(k-1,0)];p1=c[k];p2=c[k+1];p3=c[min(k+2,len(c)-1)]
        out.append(tuple(.5*(2*p1[j]+(p2[j]-p0[j])*t+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*t*t+(3*p1[j]-p0[j]-3*p2[j]+p3[j])*t**3) for j in range(len(p1))))
    return out
def belly(path,w,th,s,m,lift=.0,taper=.55):
    th*=.8; lift-=th*.3
    n=40; seg=28
    pts=[on(x,z,s,0) for x,z in spline(path,n)]
    nrm=[tree.find_nearest(p)[1] for p in pts]
    for _ in range(2):
        pts=[pts[0]]+[(pts[i-1]+pts[i]*2+pts[i+1])/4 for i in range(1,n-1)]+[pts[-1]]
        nrm=[nrm[0]]+[(nrm[i-1]+nrm[i]*2+nrm[i+1]).normalized() for i in range(1,n-1)]+[nrm[-1]]
    vs=[];fs=[];st=[]
    for i in range(n):
        u=i/(n-1); tg=(pts[min(i+1,n-1)]-pts[max(i-1,0)]).normalized()
        ac=nrm[i].cross(tg).normalized(); up=tg.cross(ac).normalized()
        if up.dot(nrm[i])<0: up=-up
        pr=.12+.88*math.sin(math.pi*u)**taper
        c=pts[i]+up*(lift+th*.25*pr)
        for k in range(seg):
            a=2*math.pi*k/seg; g=1+.07*math.sin(a*7+u*3)
            vs.append(c+ac*math.cos(a)*w*pr*g+up*math.sin(a)*th*pr*g); st.append((u,a/(2*math.pi)+len(vs)*0+w*7,0))
    for i in range(n-1):
        for k in range(seg):
            a=i*seg+k; b=i*seg+(k+1)%seg; fs.append((a,b,b+seg,a+seg))
    fs.append(tuple(range(seg))); fs.append(tuple(range((n-1)*seg,n*seg)))
    o=mesh('mus',vs,fs,m)
    at=o.data.attributes.new('st','FLOAT_VECTOR','POINT')
    for i,v in enumerate(st): at.data[i].vector=v
    return o
def tube(pts,r,m,radii=None,res=3):
    c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True
    sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,p in enumerate(pts):
        sp.points[i].co=(*p,1)
        if radii: sp.points[i].radius=radii[i]
    c.materials.append(m); return link(bpy.data.objects.new('c',c))
def ell(p,sx,sy,sz,m,rough=0,sub=4,rot=(0,0,0)):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    for v in bm.verts:
        k=1+rough*noise.noise(v.co*2.2+V(p)*3)
        v.co=V((v.co.x*sx*k,v.co.y*sy*k,v.co.z*sz*k))
    me=bpy.data.meshes.new('e'); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for q in me.polygons: q.use_smooth=True
    o=link(bpy.data.objects.new('e',me)); o.location=p; o.rotation_euler=rot; return o

for s in (-1,1):
    R,D,L=MUS
    # neck and shoulder hump
    belly([(.45,2.6),(1.05,2.25),(1.6,1.85),(2.05,1.7)],.17,.11,s,R)
    belly([(.75,2.65),(1.35,2.3),(1.85,1.95),(2.1,1.8)],.11,.08,s,D)
    belly([(.6,2.2),(1.15,1.75),(1.7,1.45),(2.2,1.25)],.16,.1,s,L)
    belly([(.8,1.55),(1.25,1.3),(1.65,1.25)],.12,.08,s,D)
    # shoulder fan
    belly([(.35,2.55),(.65,2.05),(.95,1.5)],.2,.13,s,L)
    belly([(.75,2.5),(.95,2.0),(1.05,1.45)],.17,.12,s,R)
    belly([(.0,2.3),(.4,1.95),(.85,1.45)],.17,.11,s,D)
    belly([(1.2,2.25),(1.3,1.75),(1.15,1.3)],.13,.09,s,D)
    # forelimb
    belly([(.95,1.65),(.82,1.25),(.98,.75)],.17,.14,s,R)
    belly([(1.18,1.6),(1.16,1.2),(1.12,.7)],.12,.11,s,L)
    belly([(.72,1.6),(.78,1.05),(.95,.55)],.09,.08,s,D)
    belly([(1.02,1.0),(1.05,.7),(1.1,.4)],.09,.07,s,L)
    belly([(1.22,1.1),(1.18,.75),(1.16,.42)],.06,.05,s,R)
    # flank: long sheets, ribs show between
    belly([(-.9,2.45),(-.2,2.42),(.55,2.55)],.11,.07,s,D,0,.4)
    belly([(-1.0,2.22),(-.3,2.18),(.35,2.3)],.1,.05,s,R,0,.4)
    belly([(.75,1.15),(.0,.92),(-.8,1.05)],.19,.07,s,D,0,.45)
    belly([(.65,1.38),(.05,1.14),(-.75,1.3)],.11,.05,s,L,0,.45)
    for i in range(8):
        x=.42-i*.15; pts=[on(x-.2*(j/19)**1.6,2.18-1.02*j/19,s,.03+.02*math.sin(math.pi*j/19)) for j in range(20)]
        for _ in range(4): pts=[pts[0]]+[(pts[j-1]+pts[j]*2+pts[j+1])/4 for j in range(1,19)]+[pts[-1]]
        tube(pts,.033,bone,[.45+.7*math.sin(math.pi*j/19*.85+.2) for j in range(20)])
    # rump and thigh
    belly([(-.7,2.5),(-1.3,2.3),(-1.55,1.75)],.2,.13,s,R)
    belly([(-1.15,2.55),(-1.75,2.15),(-1.85,1.55)],.17,.12,s,L)
    belly([(-.75,2.15),(-.95,1.65),(-.85,1.1)],.2,.15,s,D)
    belly([(-1.15,2.0),(-1.2,1.5),(-1.0,.95)],.19,.15,s,R)
    belly([(-1.55,1.95),(-1.55,1.4),(-1.3,.9)],.15,.12,s,L)
    belly([(-1.0,1.05),(-1.18,.75),(-1.2,.42)],.1,.08,s,R)
    belly([(-1.38,1.05),(-1.33,.75),(-1.27,.45)],.07,.06,s,D)
    # face
    belly([(2.0,1.55),(2.3,1.28),(2.65,.98)],.12,.08,s,R)
    belly([(2.1,1.32),(2.4,1.05),(2.85,.82)],.08,.06,s,D)
    belly([(2.3,1.55),(2.6,1.3),(3.0,1.05)],.07,.05,s,L)
    belly([(1.9,1.65),(2.05,1.35),(2.35,1.1)],.09,.07,s,D)
    tube([on(x,z,s,.05) for x,z in spline([(2.05,1.68),(2.3,1.62),(2.5,1.45),(2.8,1.22),(3.05,1.08)],20)],.055,bone,[1-.6*i/19 for i in range(20)])
    # eye
    e=on(2.38,1.4,s,.045); ell(e,.075,.05,.062,white); ell(e+V((.02,s*.04,0)),.036,.022,.036,iris)
    for a0,a1,r in ((10,170,.03),(190,350,.022)):
        tube([e+V((.095*math.cos(math.radians(a)),s*.025,.072*math.sin(math.radians(a)))) for a in range(a0,a1+1,16)],r,MUS[0])
    ell(on(3.05,.95,s,.0),.07,.04,.05,iris)
    # ear rim
    tube([V((1.95,s*.3,1.9)),V((1.86,s*.45,2.2)),V((1.8,s*.47,2.38))],.035,tendon,[1,.8,.3])
# spine knobs
for i in range(22):
    hit=tree.ray_cast(V((-1.45+i*.11,0,6)),V((0,0,-1)))[0]
    if hit: ell(hit+V((0,0,.02)),.05,.055,.05,bone,.2,3)
# tail and lips
tube([V((-2.0,0,2.02)),V((-2.3,0,1.55)),V((-2.36,0,1.05))],.06,MUS[1],[1,.6,.5])
tube([on(x,z,-1,.005) for x,z in spline([(2.5,.85),(2.75,.78),(3.0,.75),(3.2,.82)],14)],.022,under)
# horns
def cone(pts,r):
    q=[V(p) for p in spline(pts,24)]; tube(q,r,horn,[max(.03,(1-i/23)**.8) for i in range(24)],6)
cone([(2.92,0,1.04),(3.14,0,1.38),(3.2,0,1.75),(3.14,0,2.02)],.17)
cone([(2.55,0,1.45),(2.66,0,1.68),(2.66,0,1.88)],.11)
# forehead plate
hit=tree.ray_cast(V((2.2,0,6)),V((0,0,-1)))[0]
ell(hit+V((.05,0,-.05)),.36,.27,.13,bone,.08,5,(0,math.radians(28),0))
# stacked block bones over the feet, with three nails
def block(p,sx,sy,sz,rz):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2)
    for v in bm.verts: v.co=V((v.co.x*sx,v.co.y*sy,v.co.z*sz))
    me=bpy.data.meshes.new('k'); bm.to_mesh(me); bm.free(); me.materials.append(bone)
    o=link(bpy.data.objects.new('k',me)); o.location=p; o.rotation_euler=(random.uniform(-.1,.1),random.uniform(-.1,.1),rz)
    md=o.modifiers.new('b','BEVEL'); md.width=min(sx,sy,sz)*.75; md.segments=4
    for q in me.polygons: q.use_smooth=True
for x,y,hind,dx in LEGS:
    fx=x+dx
    for row,(z,rad,h_) in enumerate([(.5,.215,.07),(.355,.235,.075),(.2,.275,.08)]):
        for k in range(10):
            a=k/10*2*math.pi+row*.31; cx=x+dx*(.85 if row==0 else 1)
            block(V((cx+rad*math.cos(a),y+rad*.88*math.sin(a),z+random.uniform(-.012,.012))),.055,.072,h_,a)
    for a in (-.75,0,.75):
        ell(V((fx+.29*math.cos(a),y+.27*math.sin(a),.075)),.11,.095,.085,bone,.05,4)

# ---------- savanna ----------
sand=noisy(mat('sand',(.55,.35,.15),.95,.1),(.64,.43,.2),(.42,.25,.1),1.3,.35,.08)
def gh(x,y):
    d=max(0,math.hypot(x,y)-7); return min(1,d/25)*(1.2*noise.noise(V((x*.05,y*.05,0))))+.04*noise.noise(V((x*.7,y*.7,2)))*min(1,d/2+.2)
N=300
def wp(i): u=2*i/N-1; return 150*math.copysign(abs(u)**1.8,u)
mesh('ground',[(wp(i),wp(j),gh(wp(i),wp(j))-.02) for i in range(N+1) for j in range(N+1)],
     [(a,a+N+1,a+N+2,a+1) for a in (i*(N+1)+j for i in range(N) for j in range(N))],sand)
def tuft(col,blades=110):
    vs=[];fs=[]
    for _ in range(blades):
        a=random.uniform(0,6.28); r=random.random()**.5*.16; p=V((math.cos(a)*r,math.sin(a)*r,0))
        out=V((math.cos(a),math.sin(a),0)); ln=random.uniform(.25,.65); bend=random.uniform(.15,.6); w=.008
        side=V((-out.y,out.x,0))*w; o=len(vs)
        for i in range(5):
            u=i/4; c=p+V((0,0,ln*u*(1-.3*u*bend)))+out*ln*bend*u*u; k=1-u*.9
            vs+=[c-side*k,c+side*k]
        fs+=[(o+2*i,o+2*i+1,o+2*i+3,o+2*i+2) for i in range(4)]
    me=bpy.data.meshes.new('t'); me.from_pydata(vs,[],fs); me.materials.append(col); return me
straw=[mat('g%d'%i,c,.7,.2) for i,c in enumerate([(.66,.47,.17),(.5,.38,.14),(.74,.58,.26)])]
T=[tuft(straw[i%3]) for i in range(6)]
def inst(me,p,s,rz):
    o=link(bpy.data.objects.new('i',me)); o.location=p; o.scale=(s,s,s); o.rotation_euler.z=rz; return o
camxy=V((8.9,-9.0,0))
placed=0
while placed<4200:
    x=random.uniform(-28,14); y=random.uniform(-14,28)
    if (-3.2<x<4.2 and -1.7<y<1.5): continue
    t=V((x,y,0))-camxy
    if t.length<3.2: continue
    # keep the line of sight to the feet fairly clear
    axis=(V((.4,0,0))-camxy); u=t.dot(axis)/axis.length_squared
    if 0<u<1.05 and (t-axis*u).length<1.9 and random.random()<.93: continue
    if noise.noise(V((x*.22,y*.22,5)))<-.18: continue
    inst(random.choice(T),(x,y,gh(x,y)-.03),random.uniform(.55,1.15),random.uniform(0,6.3)); placed+=1
# trees and bushes
bark=noisy(mat('bark',(.14,.08,.04),.9),(.2,.12,.06),(.07,.04,.02),9,.6)
leaf=[mat('l0',(.07,.17,.035),.7,.3),mat('l1',(.13,.25,.05),.7,.3)]
def leaves(n,rx,ry,rz,m):
    vs=[];fs=[]
    for _ in range(n):
        while True:
            p=V((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-1,1)))
            if p.length<1: break
        c=V((p.x*rx,p.y*ry,p.z*rz)); o=len(vs); s=.09
        for k in range(3):
            d=V((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-.6,.6))).normalized()*s; vs.append(c+d)
        fs.append((o,o+1,o+2))
    me=bpy.data.meshes.new('lv'); me.from_pydata(vs,[],fs); me.materials.append(m); return me
C=[leaves(1500,1.15,1.15,.24,leaf[i]) for i in (0,1)]
BB=leaves(450,.9,.9,.5,leaf[0])
def tree_(x,y,s):
    z=gh(x,y); b=V((x,y,z)); fork=b+V((.1*s,0,1.5*s))
    tube([b,b+V((-.05*s,0,.8*s)),fork],.13*s,bark,[1.3,1,.85],2)
    for _ in range(5):
        tip=fork+V((random.uniform(-1.4,1.4)*s,random.uniform(-1.4,1.4)*s,random.uniform(.8,1.45)*s))
        tube([fork,fork.lerp(tip,.55)+V((0,0,.2*s)),tip],.07*s,bark,[1,.6,.3],2)
        inst(random.choice(C),tip+V((0,0,.08*s)),s*random.uniform(.65,1.0),random.uniform(0,6))
fwd=(V((.72,0,0))-camxy).normalized(); right=V((fwd.y,-fwd.x,0))
for d,l,s_ in [(24,-4,1.2),(27,3.6,1.35),(34,-1,1.1),(40,6,1.5),(45,-7,1.6),(52,1.5,1.4),(62,-3,1.8),(66,9,2),(75,-11,2),(80,4,2.2)]:
    p=camxy+fwd*d+right*l; tree_(p.x,p.y,s_)
for _ in range(110):
    p=camxy+fwd*random.uniform(22,85)+right*random.uniform(-16,16); inst(leaves(250,.9,.9,.5,leaf[0]) if False else BB,(p.x,p.y,gh(p.x,p.y)+.15),random.uniform(.4,1.0),random.uniform(0,6))
for x,y,s in [(-9,6,1.25),(-13,14,1.3),(-5,16,1.1),(-22,9,1.5),(-24,24,1.4),(2,27,1.3),(-33,18,1.6),(-16,31,1.5),(-40,36,1.8),(-6,40,1.6),(-30,48,2),(-52,22,1.9)]: tree_(x,y,s)
B=leaves(700,.9,.9,.55,leaf[0])
for _ in range(90):
    x=random.uniform(-45,5); y=random.uniform(3,48)
    if x>-6 and y<8: continue
    inst(B,(x,y,gh(x,y)+.2),random.uniform(.5,1.1),random.uniform(0,6))
# blue mountains in the distance
def ridge(R,hmax,col,seed,em):
    m=mat('mt%d'%seed,col,1,0,em); vs=[];n=220
    for i in range(n+1):
        a=math.radians(20+i*(240/n)); h_=hmax*max(.15,.55+.9*noise.noise(V((i*.045,seed,0)))+.25*noise.noise(V((i*.19,seed,1))))
        for r,z in ((R,-1),(R+9,h_*.55),(R+16,h_),(R+28,-1)): vs.append((math.cos(a)*r,math.sin(a)*r,z))
    mesh('ridge',vs,[(i*4+k,i*4+4+k,i*4+5+k,i*4+1+k) for i in range(n) for k in range(3)],m,False)
ridge(105,15,(.12,.2,.34),1,.42); ridge(135,27,(.24,.36,.55),2,.62)
# sky with big cumulus clouds and a sun disc
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sx.inputs[0])
sky=ramp(nt,[(0,(.72,.73,.7)),(.09,(.34,.56,.82)),(.3,(.07,.3,.72)),(.7,(.015,.13,.5))]); nt.links.new(sx.outputs['Z'],sky.inputs[0])
def cloud(offz):
    mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,1.7); mp.inputs['Location'].default_value=(2.1,.4,offz); nt.links.new(tc.outputs['Generated'],mp.inputs[0])
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=3.3; t.inputs['Detail'].default_value=12; t.inputs['Roughness'].default_value=.62; nt.links.new(mp.outputs[0],t.inputs[0]); return t.outputs['Fac']
a=cloud(0); b=cloud(-.07)
cov=ramp(nt,[(.5,(0,0,0)),(.585,(1,1,1))]); nt.links.new(a,cov.inputs[0])
sh=ramp(nt,[(.45,(1,.93,.82)),(.66,(.5,.55,.68))]); nt.links.new(b,sh.inputs[0])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(cov.outputs[0],mx.inputs[0]); nt.links.new(sky.outputs[0],mx.inputs[6]); nt.links.new(sh.outputs[0],mx.inputs[7])
nt.links.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.75
su=bpy.data.lights.new('s','SUN'); su.energy=4.3; su.color=(1,.89,.72); su.angle=.04
o=link(bpy.data.objects.new('s',su)); o.rotation_euler=(math.radians(55),math.radians(8),math.radians(12))
rim=bpy.data.lights.new('r','SUN'); rim.energy=2.6; rim.color=(.8,.88,1)
o=link(bpy.data.objects.new('r',rim)); o.rotation_euler=(math.radians(55),math.radians(-10),math.radians(215))
cam=bpy.data.cameras.new('c'); c=link(bpy.data.objects.new('c',cam)); sc.camera=c
c.location=(8.9,-9.0,.95); tgt=V((.72,0,1.75)); cam.lens=56
c.rotation_euler=(tgt-c.location).to_track_quat('-Z','Y').to_euler()
sd=(c.matrix_world.to_3x3()@V((0,0,0))) if False else None
bpy.context.view_layer.update()
dirw=c.matrix_world.to_3x3()@V((-.16,.42,-1)).normalized()
ell(c.location+dirw*200,1.5,1.5,1.5,mat('sun',(1,.97,.9),1,0,3),0,3)

ENGINE=os.environ.get('R_ENGINE','BLENDER_EEVEE')
sc.render.engine=ENGINE
if ENGINE=='CYCLES': sc.cycles.samples=int(os.environ.get('R_SAMPLES','32')); sc.cycles.use_denoising=True
else: sc.eevee.taa_render_samples=64; sc.eevee.use_raytracing=True
sc.view_settings.view_transform='Standard'
sc.render.resolution_x,sc.render.resolution_y=1080,1920
sc.render.resolution_percentage=int(os.environ.get('R_PERCENT','100'))
sc.render.filepath=os.path.join(OUT,'rhino.png'); t0=time.time()
bpy.ops.render.render(write_still=True)
print('render time %.0f s'%(time.time()-t0))
