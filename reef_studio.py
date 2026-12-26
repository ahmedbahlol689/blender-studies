import bpy as b, math,random,os,sys
from mathutils import Vector as V
from math import *
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=36;s.render.fps=30
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
random.seed(104);R=random.uniform;Z=V((0,0,1));F=V((0,-1,0))
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
def coll(n):
 global C
 C=b.data.collections.new(n);s.collection.children.link(C);return C
def add(n,d,p=(0,0,0)):
 o=b.data.objects.new(n,d);C.objects.link(o);o.location=p;return o
def mat(n,c,rough=.45,e=0,pattern=None):
 m=b.data.materials.new(n);m.use_nodes=True;m.diffuse_color=rgb(c);nt=m.node_tree;N=nt.nodes.new;L=nt.links.new
 bs=nt.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=rgb(c);bs.inputs['Roughness'].default_value=rough
 if e:bs.inputs['Emission Color'].default_value=rgb(c);bs.inputs['Emission Strength'].default_value=e
 if pattern:
  scale,pal,fine,depth=pattern;coord=N('ShaderNodeTexCoord');coord.location=(-920,0)
  def noise(scale,y):
   a=N('ShaderNodeTexNoise');a.location=(-680,y);a.inputs['Scale'].default_value=scale;a.inputs['Detail'].default_value=4;L(coord.outputs['Object'],a.inputs[0]);return a.outputs[0]
  ramp=N('ShaderNodeValToRGB');ramp.location=(-415,300);cr=ramp.color_ramp;cr.elements.remove(cr.elements[1])
  for j,(k,h) in enumerate(pal):
   t=cr.elements.new(k) if j else cr.elements[0];t.position=k;t.color=rgb(h)
  L(noise(scale,340),ramp.inputs[0]);L(ramp.outputs[0],bs.inputs['Base Color'])
  a=N('ShaderNodeBump');a.location=(-390,-120);a.inputs['Strength'].default_value=.42;a.inputs['Distance'].default_value=depth;L(noise(fine,-80),a.inputs['Height']);L(a.outputs[0],bs.inputs['Normal'])
 return m
def mesh(n,v,f,m,smooth=True):
 d=b.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
 if smooth:d.polygons.foreach_set('use_smooth',[True]*len(f))
 d.materials.append(m);return add(n,d)
def grid(n,rows,m,loop=True):
 l=len(rows[0]);f=[]
 for i in range(len(rows)-1):
  for j in range(l if loop else l-1):
   a=i*l+j;d=i*l+(j+1)%l;f.append((a,d,d+l,a+l))
 return mesh(n,[p for r in rows for p in r],f,m)
def angles(n):return [tau*i/n for i in range(n)]
spheres={}
def orb(n,p,r,m,N=20):
 if (m,N) in spheres:o=add(n,spheres[m,N])
 else:
  o=grid(n,[[(cos(a)*sin(u*pi/N),sin(a)*sin(u*pi/N),-cos(u*pi/N)) for a in angles(N*2)] for u in range(N+1)],m);spheres[m,N]=o.data
 o.location=p;o.scale=(r,)*3 if isinstance(r,(int,float)) else r;return o
def tube(n,P,r,m,N=10):
 P=list(map(V,P));u=V((.12,.9,.32));rows=[]
 for j,p in enumerate(P):
  t=(P[min(j+1,len(P)-1)]-P[max(0,j-1)]).normalized();u=(u-t*t.dot(u)).normalized();v=t.cross(u)
  rows.append([p+(u*cos(a)+v*sin(a))*(r[j] if isinstance(r,list) else r) for a in angles(N)])
 return grid(n,rows,m)
def smooth(P,k=8):
 P=list(map(V,P));P=[P[0]]+P+[P[-1]];out=[]
 for a,h,c,d in zip(P,P[1:],P[2:],P[3:]):
  for i in range(k):
   t=i/k;out.append(h+.5*((c-a)*t+(2*a-5*h+4*c-d)*t*t+(3*h-a-3*c+d)*t**3))
 return out+[P[-2]]
skin=mat('Vermilion | mottled chromatophores','DB5324',.37,0,(4.8,[(.23,'571322'),(.41,'A22710'),(.52,'DE4B18'),(.62,'F58439'),(.67,'FFB75C'),(.7,'FFDB98')],43,.02))
lip=mat('Apricot | oral membrane','FFA673',.43,0,(7,[(.3,'CB5033'),(.57,'FFAD72'),(.72,'FFE7B9')],70,.005))
ivory=mat('Porcelain | acetabulum','FFDBAD',.31);hole=mat('Cup centres','AE4D31')
black=mat('Obsidian pupils','0B0814',.14);iris=mat('Copper iris','FFAC34',.34,.08,(2,[(.3,'833315'),(.5,'F9981D'),(.68,'FFCF46')],23,.008))
glint=mat('Catchlight','FFF6D3',.2,2)
hero=coll('01  /  Mantle • skin')
profile=[(-.32,.02,0),(-.22,.46,0),(-.05,.67,0),(.15,.79,0),(.42,.75,0),(.68,.68,.04),(.91,.72,.15),(1.2,.87,.32),(1.58,.88,.5),(1.93,.73,.65),(2.14,.44,.72),(2.24,.02,.74)]
rows=[]
for z,r,y in smooth(profile):
 rows.append([V((r*cos(a)-y*.44,y+r*sin(a)*.94,z)) for a in angles(96)])
body=grid('Mantle | continuous hood',rows,skin)
for side in [-1,1]:
 x=.545*side
 o=orb('Raised brow',(x,-.398,.614),(.364,.364,.363),skin)
 for off,w,h,m in [(0,.261,.245,black),(.028,.232,.199,iris),(.127,.203,.084,black)]:
  o=orb('Lens',(x,-.697-off,.605), (w,.115 if m==iris else .076,h),m,32);o.rotation_euler.y=-side*.105
 orb('Spark',(x-.083,-.895,.657),.027,glint,10)
 orb('Spark',(x-.035,-.893,.68),.012,glint,8)
 tube('Supraocular fold',[(x+.292*cos(a*pi/32),-.686,.595+.249*sin(a*pi/32)) for a in range(33)],[.029+.046*sin(a*pi/32) for a in range(33)],skin,16)
for j in range(105):
 z=R(.95,2.12);a=R(-2.99,-.18);r,y=next((v[1],v[2]) for v in smooth(profile) if v.x>z);w=R(.013,.041)
 orb('Papilla',(r*cos(a)-y*.44,y+r*sin(a)*.94,z),(w,w,w*.77),skin,8)
arms=coll('02  /  Eight arms • dermal layer')
# Centre lines from the oral disc to the tips, four independent poses per side
paths=[
[(.22,.13,.11),(.76,.31,-.27),(1.42,.63,-.17),(2.12,.86,.51),(2.34,.91,1.17),(2.08,.85,1.51),(1.78,.74,1.4),(1.82,.69,1.15),(2,.65,1.18)],
[(.27,0,.12),(.83,.08,-.16),(1.37,.08,-.47),(2.05,-.09,-.31),(2.45,-.22,-.5),(2.55,-.31,-.83),(2.34,-.4,-1.02),(2.22,-.41,-.81),(2.34,-.44,-.72)],
[(.19,-.24,.16),(.66,-.51,-.19),(.94,-.69,-.89),(1.43,-.91,-1.43),(1.91,-1.06,-1.29),(1.91,-1.13,-1.04),(1.64,-1.2,-.88),(1.55,-1.18,-1.09),(1.71,-1.16,-1.17)],
[(.05,-.34,.1),(.29,-.71,-.25),(.4,-1.03,-.95),(.31,-1.29,-1.53),(.61,-1.58,-1.94),(.97,-1.7,-1.77),(1.05,-1.76,-1.47),(.82,-1.8,-1.36),(.7,-1.77,-1.52)]]
cups=coll('03  /  Suckers • double rows')
def cup(p,d,r):
 u=d.cross(Z if abs(d.z)<.94 else F).normalized();v=d.cross(u)
 rows=[[p+r*(d*z+w*(u*cos(a)+v*sin(a))) for a in angles(14)] for w,z in [(1,-.24),(1,.12),(.92,.33),(.74,.45),(.55,.36),(.44,.12),(.31,.03),(.01,.01)]]
 o=grid('Sucker',rows,ivory);o.data.materials.append(hole)
 for poly in list(o.data.polygons)[-28:]:poly.material_index=1
armdata=[]
for side in [-1,1]:
 for j,ctrl in enumerate(paths):
  if side<0 and j==0:ctrl=[(.22,.13,.13),(.84,.3,-.24),(1.35,.46,.08),(1.41,.59,.97),(1.64,.59,1.74),(2,.51,1.9),(2.23,.44,1.55),(2.02,.34,1.34),(1.88,.32,1.5)]
  if side<0 and j==3:ctrl=[(.05,-.34,.1),(.24,-.69,-.3),(.31,-.88,-.86),(.74,-1.19,-1.25),(.83,-1.44,-1.74),(.54,-1.64,-2),(.22,-1.73,-1.94),(.16,-1.74,-1.68),(.33,-1.73,-1.61)]
  P=smooth([(side*x,y,z+(sin(i*.8+j)*.09 if side<0 and j in (1,2) else 0)+(-.12 if side<0 and j==0 and i>=4 else 0)) for i,(x,y,z) in enumerate(ctrl)],12)
  frames=[];rows=[];u=V((0,-1,-.4));run=0
  for k,p in enumerate(P):
   t=(P[min(k+1,len(P)-1)]-P[max(0,k-1)]).normalized();u=(u-t*t.dot(u)).normalized();v=t.cross(u)
   f=k/(len(P)-1);r=.303*(1-f)**1.31+.009
   phi=side*(.85*sin(f*6+j*1.7)+.75)
   d=u*cos(phi)+v*sin(phi);e=t.cross(d)
   frames.append((p,r,d,e));rows.append([p+r*(d*cos(a)+e*sin(a)) for a in angles(36)])
   run+=(p-P[k-1]).length if k else 0
   if k>=9 and run>r*.78 and f<.89:
    run=0;C=cups
    for sg in [-1,1]:
     D=d*.926+e*.377*sg;cup(p+r*D,D,r*.346)
  C=arms;o=grid('Arm %d'%(len(armdata)+1),rows,skin);o.data.materials.append(lip)
  for poly in o.data.polygons:
   if poly.index%36 in (*range(5),*range(31,36)):poly.material_index=1
  armdata.append(frames)
env=coll('05  /  Basalt reef • sand ripples')
sand=mat('Lagoon sand','768981',.86,0,(2,[(.17,'164D63'),(.46,'6A8789'),(.8,'ACC0AF')],100,.038))
rock=mat('Porous lava','364961',.83,0,(1.86,[(.24,'10192D'),(.47,'214254'),(.6,'476357'),(.7,'C39267')],16,.15))
def floor(x,y):return -2.45+.052*sin(5*y+x*.8+sin(x*2))+.056*sin(3*x+y)+.43*sin(.48*x+.3*y)**2
grid('Sand waves',[[(i*.16,j*.16,floor(i*.16,j*.16)) for i in range(-70,71)] for j in range(-42,104)],sand,False)
def crag(x,y,z,w):
 o=orb('Crag',(x,y,z),(w,w*.82,w*1.28),rock,17);o.data=o.data.copy()
 for p in o.data.vertices:
  a,h,c=p.co;p.co*=1+.12*sin(7*a+4*c)*cos(h*6+c*3)+.09*sin(h*7+c)+R(-.044,.044)
 o.rotation_euler.z=R(-3,3)
for side in [-1,1]:
 for i in range(20):
  y=R(1,11);w=R(.74,2.58);crag(side*(R(2.2,4.4)+w),y,R(-2.2,.62),w)
 for i in range(6):crag(side*R(2.1,3.4),R(-4,-.5),-2.15,R(.41,.91))
for i in range(155):
 x=R(-4,4);y=R(-5,6);w=R(.024,.135);orb('Gravel',(x,y,floor(x,y)),(w,w*.86,w*.62),rock,6)
garden=coll('06  /  Gorgonians • tube sponges')
fan=mat('Sea fans','F23920',.56,.18);gold=mat('Yellow sponge','FF9823',.53,.1);kelp=mat('Seagrass','288064',.53)
def branch(p,a,l,d):
 q=p+V((l*sin(a),R(-.06,.06),l*cos(a)))
 tube('Gorgonian',[p,(p+q)*.5+V((R(-.04,.04),0,0)),q],[l*.099,l*.072,l*.055],fan,6)
 if d:
  for j in [-1,1]:branch(q,a+j*R(.18,.66),l*R(.62,.86),d-1)
for side in [-1,1]:
 for x,y,z,l in [(2.1,-2.3,-2,.36),(2.64,1,-1.8,.62),(3.26,3,.1,.46)]:branch(V((side*x,y,z)),R(-.32,.32),l,6)
 for j in range(24):
  x=side*R(1.38,2.6);y=R(-3.9,-2);p=V((x,y,floor(x,y)));w=R(.046,.136);h=R(.31,.83);v=V((R(-.26,.26),0,h))
  grid('Tube sponge',[[p+v*t+V((w*r*cos(a),w*r*sin(a),0)) for a in angles(13)] for t,r in [(0,.54),(.87,1),(1,1.07),(1.04,.91),(1,.8),(.32,.59)]],gold)
 for j in range(88):
  x=side*R(1.5,3.2);y=R(-3.2,3.8);h=R(.34,1.35);dx=R(-.23,.23)
  tube('Grass',[(x+dx*t+.07*sin(t*7),y,floor(x,y)+t*h) for t in [0,.2,.4,.6,.8,1]],[.023,.027,.023,.019,.011,.001],kelp,5)
coll('07  /  Light • ocean')
s.world=b.data.worlds.new('Shallow water');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.018,.29,.48,1);bg.inputs[1].default_value=.48
# Underwater gradient and shafts on distant curved cyclorama
m=mat('Sun shafts','154689');nt=m.node_tree;N=nt.nodes.new;L=nt.links.new
em=N('ShaderNodeEmission');L(em.outputs[0],nt.nodes.get('Material Output').inputs[0]);attr=N('ShaderNodeVertexColor');attr.layer_name='Depth';L(attr.outputs[0],em.inputs[0])
o=grid('Open water',[[(i*.08,14,j*.22) for i in range(-136,137)] for j in range(-40,62)],m,False)
c=o.data.color_attributes.new(name='Depth',type='FLOAT_COLOR',domain='POINT')
for i,v in enumerate(o.data.vertices):
 x,y,z=v.co;q=(x+3)/(19-z);r=(.5+.5*cos(65*q+sin(q*48)))**4;h=exp((z-8)*.205)*(.74+.22*r+.033*cos(134*q)+.026*cos(q*230))
 c.data[i].color=(.002+.04*h,.021+.54*h,.062+.82*h,1)
def aim(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(p,t,power,w,color):
 a=b.data.lights.new('Softbox','AREA');a.energy=power;a.shape='DISK';a.size=w;a.color=color;o=add('Light',a,p);aim(o,t)
light((-3,-4,6),(0,0,0),740,3.3,(1,.83,.64))
light((1,3,4),(0,0,0),940,2.6,(.22,.95,1))
light((4,-3,2),(0,0,.3),360,3,(.4,.74,1))
light((-3,2,7),(0,5,-2),740,4,(.24,.76,1))
dust=mat('Plankton','81DCEE',.5,.56)
for i in range(280):orb('Plankton',(R(-5,5),R(1,10),R(-2,7)),R(.004,.018),dust,4)
cam=add('Portrait • reveal',b.data.cameras.new('Reef lens'),(1.36,-11.7,1.65));s.camera=cam;cam.data.lens=39;aim(cam,(0,0,.14))
cam.data.dof.use_dof=True;cam.data.dof.focus_distance=10.7;cam.data.dof.aperture_fstop=.28;cam.data.dof.focus_distance=11.25
def render(name,pct,samples):
 s.cycles.samples=samples;s.render.resolution_percentage=pct;s.render.filepath=os.path.abspath(name+'.png');b.ops.render.render(write_still=True)
anatomy=coll('04  /  Cutaway • muscle bundles')
muscle=mat('Myofibres','BB2827',.39,0,(7,[(.2,'620B15'),(.5,'AE1B21'),(.7,'E24E39')],80,.008))
tendon=mat('Fascia','F48A61',.42)
blue=mat('Oxygenated hemolymph','1EBBFF',.25,.32)
deep=mat('Vein','1A5F9E',.24,.12)
heart=mat('Myocardium','EE1A28',.27,.04,(5,[(.3,'B00B24'),(.54,'E81823'),(.7,'FF5746')],23,.005))
nerve=mat('Axial cord','FFCC4B',.32,.58)
for K in armdata:
 grid('Hydrostat',[[p+r*.95*(d*cos(a)+e*sin(a)) for a in angles(36)] for p,r,d,e in K],muscle)
 for j,a in enumerate(angles(28)):
  P=[];rad=[]
  for i,(p,r,d,e) in enumerate(K):
   h=a+.38*sin(i*.042)
   P.append(p+.945*r*(d*cos(h)+e*sin(h)));rad.append(r*(.058 if j%4 else .036))
  tube('Longitudinal bundle',P,rad,muscle if j%4 else tendon,6)
 tube('Axial nerve • diagram',[p+F*r*1.014 for p,r,d,e in K],[.044*r+.003 for p,r,d,e in K],nerve,7)
# Open front wall of mantle
rows=[]
for z,r,y in smooth(profile):
 rows.append([V((r*cos(a)-y*.44,y+r*sin(a)*.94,z)) for a in [-.59+j*(pi+1.18)/64 for j in range(65)]])
o=grid('Inner mantle wall',rows,muscle,False);w=o.modifiers.new('Mantle thickness','SOLIDIFY');w.thickness=.037
for j in [0,-1]:tube('Cut edge',[row[j] for row in rows],.032,tendon)
for i in [-1,1]:
 for j in range(7):
  tube('Mantle muscle',[row[j if i==1 else -j-1] for row in rows],.015,tendon if j%3==0 else muscle)
orb('Head musculature',(0,-.02,.27),(.69,.53,.54),muscle,40)
for i in [-1,1]:
 for j in range(16):
  a=j*.102
  tube('Radial muscle',[(i*(.14+.62*sin(a)),.08-.67*cos(a),.59), (i*(.24+.55*sin(a)),-.7*cos(a),.28),(i*(.32+.43*sin(a)),-.64*cos(a),0)],[.022,.028,.017],muscle if j%4 else tendon,7)
for i in [-1,1]:
 x=.49*i
 for j in range(19):
  z=1.05+j*.043;w=.13*sin((j+1)*pi/21)**.65
  tube('Gill leaflet',[(x-.12-w,.04,z),(x-.1,-.07,z+.045),(x-.09+w,.035,z+.02)],[.012,.029,.012],tendon,9)
 tube('Gill vein',smooth([(x,.03,.83),(x-.1,-.095,1.27),(x-.09,-.09,1.81)]),.024,blue)
 tube('Branchial conduit',smooth([(x,-.16,.96),(x*.84,-.37,.69),(.28*i,-.57,.38),(.56*i,-.55,.025)]),.034,deep)
 tube('Oxygen return',smooth([(x-.11,-.09,1.76),(x*.56-.12,-.19,1.91),(-.12+.09*i,-.29,1.74),(-.1,-.32,1.48)]),.029,blue)
tube('Main vessel',smooth([(-.09,-.35,1.25),(.03,-.38,.94),(-.09,-.55,.64),(.03,-.61,.21)]),.055,blue)
for j,(x,y,z,r) in enumerate([(-.1,-.34,1.39,.312),(-.53,-.33,.89,.193),(.43,-.36,.89,.193)]):
 g=objname=['Systemic','Branchial L','Branchial R'][j]
 for i in [-1,1]:
  o=orb(g,(x+i*r*.28,y,z),(.61*r,.67*r,.91*r),heart,24);o.rotation_euler.y=i*.32
  tube(g+' • vessel',smooth([(x+i*r*.31,y,z+.53*r),(x+i*.41*r,y-.05,z+1.06*r),(x+i*r*.77,y+.05,z+1.32*r)]),r*.136,blue if i>0 else deep)
 for i in [-1,1]:
  tube('Heart capillary',[(x+i*(.16+.5*t)*r,y-r*(.68-.24*t),z+r*(.52-1.05*t)) for t in [0,.2,.4,.6,.8,1]],r*.029,tendon)
def mode(cut):
 for group in [hero,arms]:group.hide_render=cut;group.hide_viewport=cut
 anatomy.hide_render=not cut;anatomy.hide_viewport=not cut
for K in armdata:
 P=[V((.03,-.61,.21))]+[p+F*(r*1.026)+e*.06*(1-i/26) for i,(p,r,d,e) in enumerate(K[:26])]
 tube('Peripheral branch',P,[.022*(1-i/27)+.003 for i in range(27)],blue,8)
mode(False)
anatomy.hide_render=False;anatomy.hide_viewport=False
s.name='01 • Reef | Skin'
inside=s.copy();inside.name='02 • Reef | Cutaway';inside.use_fake_user=True
for layer in [hero,arms]:inside.collection.children.unlink(layer)
s.collection.children.unlink(anatomy)
for scene in (s,inside):
 scene.render.resolution_percentage=100;scene.cycles.samples=18;scene.render.filepath='//'+('Cutaway' if scene==inside else 'Reef')+'.png'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False
  a.spaces.active.shading.color_type='MATERIAL'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Reef-Octopus.blend'),compress=True)
inside.cycles.samples=10
b.ops.render.render(scene=inside.name,write_still=True)
