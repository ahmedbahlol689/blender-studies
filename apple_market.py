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
s.render.engine='BLENDER_WORKBENCH';s.display.render_aa='FXAA'
sh=s.display.shading;sh.color_type='MATERIAL';sh.light='STUDIO';sh.studio_light='paint.sl';sh.show_cavity=True;sh.cavity_type='BOTH';sh.cavity_valley_factor=1.55;sh.curvature_ridge_factor=.68
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.frame_end=252
s.render.resolution_percentage=100;s.render.image_settings.compression=8
s.world=b.data.worlds.new('Sky');s.world.color=rgb('8BDADE')[:3]
def key(o,f,prop,v):
 setattr(o,prop,v);o.keyframe_insert(data_path=prop,frame=f)
def loc(o,f,*v):key(o,f,'location',v)
def rot(o,f,*v):key(o,f,'rotation_euler',v)
def size(o,f,v):key(o,f,'scale',(v,)*3 if type(v)!=tuple else v)
def node(n,p=(0,0,0),parent=None):
 o=add(n,None,p);o.parent=parent;return o
def par(o,g):o.parent=g;return o
def ball(g,p,r,m,n='Detail',N=18):return par(orb(n,p,r,m,N),g)
def rod(g,pts,rad,m,n='Trim'):
 return par(tube(n,smooth(pts,5),rad,m,12),g)
def box(g,p,r,m,w=.03):
 x,y,z=r;v=[(i*x,j*y,k*z) for k in [-1,1] for j in [-1,1] for i in [-1,1]]
 o=mesh('Timber',v,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m,False);o.location=p;o.parent=g
 if w:
  mod=o.modifiers.new('Bevel','BEVEL');mod.width=w;mod.segments=3
 return o
def lathe(g,P,m,n='Turned',N=44):
 return par(grid(n,[[(x*cos(a),y*sin(a),z) for a in angles(N)] for z,x,y in smooth(P,5)],m),g)
def hoop(g,p,r,h,m,w):
 return par(tube('Edge',[(p[0]+r*cos(a),p[1]+h*sin(a),p[2]) for a in angles(56)+[tau]],w,m,9),g)
skin,blush,nose,teal,darkteal,gold,red,hair,hair2,cream,white,black,brown,iris,wood,oak,brass,bread,crust,score,leaf,apple,shadow,wall,brick,pink,blue=[mat(n,c) for n,c in [
('Honey','FFAE71'),('Cheeks','EE774D'),('Nose','FF9060'),('Turquoise','118B93'),('Seam','075266'),('Saffron','FFBA16'),('Apron','AB4026'),('Espresso','2B1614'),('Curls','452219'),('Flour','FFE7B5'),('White','FFF9E8'),('Ink','1E0F16'),('Leather','693117'),('Chestnut','914317'),('Walnut','8D4325'),('Cedar','C1743F'),('Wicker','EFB15A'),('Bread','F5A040'),('Crust','CF681E'),('Score','FFE699'),('Leaf','59A34E'),('Apple','E62021'),('Depth','421F20'),('Stucco','FFCA86'),('Terracotta','DA6340'),('Flowers','FC4378'),('Harbour','68C2D7')]]
def loaf(g,p,sz=1):
 a=node('Sourdough',p,g);a.scale=(sz,)*3
 ball(a,(0,0,.06),(.57,.345,.29),bread)
 ball(a,(0,0,-.06),(.54,.327,.19),crust)
 for x in [-.26,-.086,.088,.26]:
  pts=[]
  for t in [-.91,-.68,-.43,-.12,.2,.48,.69]:
   q=x+t*.09;r=sqrt(1-(q/.57)**2);pts.append((q,.345*sin(t)*r,.059+.29*cos(t)*r))
  rod(a,pts,.025,score)
 for i in range(16):
  x=R(-.42,.42);t=R(-1.35,-.7);r=sqrt(1-(x/.57)**2)
  ball(a,(x,.345*sin(t)*r,.06+.29*cos(t)*r),(.009,.01,.019),cream,N=5)
 return a
def fruit(g,p,w=1):
 a=node('Apple',p,g);a.scale=(w,)*3
 lathe(a,[(-.177,.001,.001),(-.187,.081,.08),(-.1,.154,.15),(.026,.201,.19),(.137,.17,.17),(.174,.104,.104),(.13,.005,.005)],apple)
 rod(a,[(0,0,.12),(0,0,.22),(.04,0,.274)],.013,brown)
 ball(a,(.098,0,.246),(.083,.034,.025),leaf).rotation_euler.y=-.32
 ball(a,(-.084,-.15,.103),(.019,.012,.033),score, N=8)
 return a
C=coll('01 • The orchard')
farmer=node('Farmer',(-1.06,0,0));farmer.rotation_euler.z=.89
C2=coll('02 • The bakery')
baker=node('Baker',(1.04,.47,0));baker.rotation_euler.z=-.83
def person(g,big):
 global C
 C=C2 if big else b.data.collections[0]
 w=.76 if big else .48
 body=lathe(g,[(.07,.01,.01),(.12,w,.42),(.72,w*1.03,.48 if big else .36),(1.24,w,.43 if big else .33),(1.49,w*.7,.3),(1.56,.2,.2)],cream if big else teal)
 ball(g,(0,0,1.61),(.239,.218,.31),skin)
 if big:
  ball(g,(0,-.29,.75),(.68,.335,.65),red)
  for i in [-1,1]:
   rod(g,[(i*.44,.2,1.4),(i*.41,-.05,1.53),(i*.36,-.36,1.31),(i*.38,-.48,1.01)],.067,brown)
   ball(g,(i*.37,-.483,1.18),.048,brass)
 else:
  hoop(g,(0,0,.64),w+.01,.38,brown,.069)
  box(g,(0,-.415,.64),(.116,.043,.083),brass)
  hoop(g,(0,0,1.52),.27,.275,gold,.097)
  for i in [-1,1]:
   rod(g,[(i*.27,.03,1.55),(i*.21,-.27,1.49),(0,-.395,1.34)],.074,gold)
   ball(g,(i*.066,-.39,1.213),(.061,.048,.164),gold).rotation_euler.y=-.36*i
  ball(g,(0,-.41,1.347),.091,gold)
 h=node('Face',(0,0,2.14 if big else 2.18),g)
 W=.744 if big else .621
 ball(h,(0,0,0),(W,.59,.692),skin,'Face',35)
 ball(h,(0,-.196,-.246),(W*.911,.486,.479 if big else .412),skin,'Jaw',33)
 for i in [-1,1]:
  ball(h,(i*W,-.03,-.031),(.125,.119,.169),skin)
  ball(h,(i*(W+.03),-.129,-.035),(.06,.039,.094),blush)
  if big:
   ball(h,(i*.61,.05,.161),(.16,.39,.255),hair2)
  x=i*(.26 if big else .226)
  eye=node('Blink',(x,-.542,.04),h)
  ball(eye,(0,0,0),(.144,.088,.157 if big else .182),white)
  dx=-.032 if big else .037
  ball(eye,(dx,-.079,0),(.098,.04,.115),iris)
  ball(eye,(dx,-.1,.006),(.076,.038,.094),black)
  ball(eye,(dx-.03,-.136,.052),.026,white)
  ball(eye,(dx+.025,-.136,-.016),.011,white)
  for f in ([69,126,172,231] if big else [51,107,163,202]):
   size(eye,f,1);size(eye,f+2,(1,1,.047));size(eye,f+5,1)
  brow=node('Brow',(x,-.55,.28),h)
  rod(brow,[(-.158,.033,-.016),(-.074,-.015,.018),(.05,-.02,.023),(.149,.018,-.01)],.043 if big else .036,hair)
  for f,t in [(1,0),(123,.04),(148,-.054 if big else .069),(170,-.045 if big else .06),(216,0)]:
   loc(brow,f,x,-.57,.272+t);rot(brow,f,0,i*(.16 if not big else -.17)*(2 if f==148 else 1),i*.29)
  if not big:
   for j in range(4):ball(h,(i*(.268+.037*j),-.635+.026*j,-.165+.023*sin(j*4)),.012,brown,N=6)
 if big:
  for i in [-1,1]:
   P=smooth([(0,-.736,-.154),(i*.173,-.746,-.163),(i*.34,-.685,-.228),(i*.411,-.62,-.351),(i*.469,-.6,-.281)])
   par(tube('Moustache',P,[.127*(1-(j/len(P))**2)+.006 for j in range(len(P))],hair,16),h)
  ball(h,(0,-.702,-.041),(.224,.19,.161),nose)
 else:
  ball(h,(0,-.662,-.105),(.114,.117,.096),nose)
  ball(h,(0,.074,.321),(.678,.642,.492),hair)
  for a in angles(15):
   q=ball(h,(.557*cos(a),.489*sin(a),.428+.096*sin(3*a)),(.221,.221,.215),random.choice([hair,hair2]));q.rotation_euler.y=a
  for i in [-1,1]:
   for j in range(3):ball(h,(i*.551,.065+j*.147,.17-j*.12),(.155,.253,.24),hair)
  for j in range(7):
   q=ball(h,(-.41+.123*j,-.322,.568+.114*sin(j*.96)),(.17,.217,.258),hair if j%3 else hair2);q.rotation_euler.y=.76
  for j in range(4):
   P=smooth([(-.5+j*.023,-.31,.408),(-.424+j*.031,-.53,.503),(-.307+j*.06,-.526,.67),(-.087+j*.083,-.341,.755)])
   par(tube('Locks',P,[.057*sin(pi*k/len(P))+.003 for k in range(len(P))],hair2 if j==1 else hair,10),h)
 mouth=node('Reaction',(0,-.68,-.347 if big else -.307),h)
 rod(mouth,[(-.144,.021,.033),(-.071,.004,.002),(0,0,-.01),(.075,.004,.002),(.145,.021,.039)],.018,black)
 if not big:
  m=ball(h,(0,-.677,-.321),.001,black)
  for f,v in [(1,.001),(137,.001),(149,.104),(174,.087),(217,.061),(252,.073)]:
   size(m,f,(v,.019,1.19*v));size(mouth,f,1 if f<140 else .18)
 return h
hf=person(farmer,False);hb=person(baker,True)
for f,a,t in [(1,.01,.03),(55,.17,.015),(75,-.14,.01),(113,.16,-.02),(137,.09,0),(149,-.26,-.05),(168,-.18,.19),(213,.06,.05),(252,.03,-.04)]:
 rot(hf,f,t,a*.5,a+.18);rot(hb,f,t*.52,-a*.26,(-.19 if f<130 else .06)+.23*sin(f*.19)*(f>130))
C=coll('03 • The offer')
basket=node('Three apples')
lathe(basket,[(-.255,.04,.04),(-.23,.331,.29),(.054,.475,.395),(.08,.457,.381),(-.14,.322,.26)],wood)
for j in range(12):
 z=-.22+.026*j
 hoop(basket,(0,0,z),.337+j*.0126,.294+j*.009,brass if j%2 else oak,.016)
for a in angles(21):
 rod(basket,[(.334*cos(a),.29*sin(a),-.23),(.41*cos(a),.346*sin(a),-.08),(.47*cos(a),.39*sin(a),.065)],.014,oak)
hoop(basket,(0,0,.086),.478,.402,brass,.035)
for j,(x,y,z) in enumerate([(-.216,-.102,.172),(.198,-.095,.149),(.003,.157,.232)]):fruit(basket,(x,y,z),1.05)
for f,x,z in [(1,-.68,1.18),(34,-.65,1.24),(73,-.74,1.09),(91,-.49,1.33),(115,-.43,1.32),(139,-.4,1.31),(148,-.66,1.17),(168,-.72,1.16),(232,-.66,1.11),(252,-.65,1.1)]:
 loc(basket,f,x,-.966,z);rot(basket,f,.04*sin(f*.18),.047*sin(f*.17),.12*sin(f*.1))
def bone(n,g,a,b0,r,m):
 start=V(a);end=V(b0);o=ball(g,(start+end)*.5,(r,r,(start-end).length/2+r*.55),m,n);o.rotation_euler=(end-start).to_track_quat('Z','Y').to_euler();return o
def follow(a,g,p,r,m,n):
 pivot=node(n,a)
 o=ball(pivot,(0,0,.5),(r,r,.61),m)
 t=node('Wrist',p,g)
 con=pivot.constraints.new('DAMPED_TRACK');con.target=t;con.track_axis='TRACK_Z'
 con=pivot.constraints.new('STRETCH_TO');con.target=t;con.rest_length=1;con.volume='NO_VOLUME';con.track_axis='TRACK_X' if False else 'TRACK_X'
 return o
def stretch(a,g,p,r,m):
 pivot=node('Forearm',a)
 t=node('Wrist',p,g);o=ball(pivot,(0,.49,0),(r,.645,r),m)
 c=pivot.constraints.new('STRETCH_TO');c.target=t;c.rest_length=1;c.volume='NO_VOLUME'
for i in [-1,1]:
 shoulder=(-1.06+.28*i,.33*i,1.32);elbow=(-1.13+.386*i,-.51+.31*i,.82)
 bone('Sleeve',None,shoulder,elbow,.189,teal)
 ball(None,elbow,.142,skin)
 stretch(elbow,basket,(.06*i,-.29*i,-.2),.136,skin)
 palm=ball(basket,(.07*i,-.318*i,-.158),(.23,.087,.113),skin)
 for j in range(4):
  bone('Fingers',basket,(.097,-.35*i,-.196+j*.046),(.296-.021*abs(j-1),-.306*i,-.167+j*.046),.034,skin)
 bone('Thumb',basket,(-.064,-.393*i,-.132),(.073,-.41*i,.013),.051,skin)
loaf(None,(1.05,-.46,1.043),1.09)
bone('Sleeve',None,(1.45,.05,1.32),(1.65,-.25,.96),.247,cream)
bone('Forearm',None,(1.66,-.27,.96),(1.31,-.69,.954),.168,skin)
ball(None,(1.27,-.732,.966),(.198,.092,.154),skin)
for j in range(4):bone('Fingers',None,(1.28,-.77,.89+j*.062),(1.071-.027*sin(j),-.795,.91+j*.065),.044,skin)
bone('Sleeve',None,(.64,.83,1.33),(.38,.033,.95),.227,cream)
ball(None,(.401,-.007,.963),.167,skin)
hand=node('Refusal')
stretch((.4,-.01,.97),hand,(0,0,-.155),.147,skin)
ball(hand,(0,0,.047),(.209,.102,.242),skin)
for j in range(4):
 x=-.15+.1*j;top=[.428,.514,.537,.47][j]
 bone('Finger',hand,(x,0,.174),(x*1.24,-.024,top),.057,skin);ball(hand,(x*1.24,-.024,top),.055,skin)
bone('Thumb',hand,(.14,-.01,-.036),(.31,-.044,.127),.079,skin)
for f,z,x,t in [(1,.816,.49,1.16),(111,.816,.49,1.16),(122,.92,.418,.93),(134,1.94,.083,-.15),(141,1.76,.169,-.06),(153,1.8,.181,-.12),(168,1.79,.142,-.12),(215,1.69,.13,-.06),(252,1.716,.124,-.06)]:
 loc(hand,f,x,-.74,z);rot(hand,f,t,-.21,-.53)
C=coll('04 • Market street')
box(None,(1.59,-.281,.382),(1.596,.45,.382),wood)
for j in range(16):box(None,(.096+j*.198,-.749,.39),(.096,.027,.392),wood if j%2 else oak,.015)
box(None,(1.59,-.28,.776),(1.627,.527,.078),oak)
box(None,(1.59,-.804,.76),(1.619,.024,.03),brass)
box(None,(2.25,2.18,1.46),(2.55,.18,2.92),wall)
box(None,(1.622,1.91,1.73),(1.625,.081,1.56),shadow)
for j in range(5):
 z=.45+j*.655;box(None,(1.66,1.664,z),(1.72,.302,.054),wood)
 for i in range(4):loaf(None,(.383+i*.84,1.628,z+.206),.714)
for i in range(11):
 x=-.636+i*.426;m=teal if i%2 else gold
 o=box(None,(x,.646,3.486),(.214,1.55,.078),m);o.rotation_euler.x=.22
 box(None,(x,-.852,3.112),(.213,.05,.143),m)
 ball(None,(x,-.852,2.988),(.211,.053,.132),m)
for x in [-.721,2.36]:
 box(None,(x,1.27,1.803),(.076,.076,1.85),wood)
for i in range(10):
 x=-6+i*1.1;y=R(5,7);h=R(2.5,5)
 box(None,(x,y,h/2),(.532,.688,h/2),random.choice([wall,cream,brass]))
 box(None,(x,y,h),(.592,.77,.082),brick)
 for z in [1.13,2.43,3.76]:
  if z>h-.25:continue
  box(None,(x,y-.699,z),(.288,.028,.413),darkteal)
  for j in [-1,1]:box(None,(x+.25*j,y-.77,z),(.092,.056,.4),teal)
for j in range(60):
 ball(None,(R(-2.7,-.73),R(2.9,3.63),R(2.8,3.7)),R(.067,.177),leaf if j%3 else pink,N=8)
for j in range(8):
 x=R(1.71,2.04);h=R(1.43,1.86)
 rod(None,[(1.88,-.5,.83),(x,-.49,h-.2),(x+.02,-.49,h)],.009,gold)
 for k in range(7):
  ball(None,(x+.033*(-1)**k,-.495,h-.23+k*.038),(.027,.026,.067),brass).rotation_euler.y=.47*(-1)**k
vase=node('Pitcher',(1.88,-.49,.86));lathe(vase,[(0,.14,.14),(.17,.18,.18),(.34,.1,.1),(.39,.12,.12)],teal)
C=coll('05 • Camera')
cam=add('Market portrait',b.data.cameras.new('Prime'));cam.data.lens=50;s.camera=cam
focus=node('Aim');c=cam.constraints.new('TRACK_TO');c.track_axis='TRACK_NEGATIVE_Z';c.up_axis='UP_Y';c.target=focus
for f,p,point in [(1,(-.28,-4,2.4),(-.649,-.95,1.31)),(49,(-.02,-4.65,2.28),(-.57,-.85,1.4)),(50,(1.45,-4.18,1.72),(1.03,-.37,1.15)),(82,(1,-4.45,1.98),(1.03,-.3,1.32)),(83,(-.6,-10.18,2.18),(0,-.23,1.63)),(153,(.36,-9.9,2.1),(0,-.19,1.64)),(154,(-.42,-6.6,2.09),(.639,-.25,2.04)),(189,(-.27,-5.95,2.13),(.627,-.3,2.11)),(190,(1.25,-6.6,2.2),(-.89,-.14,2.07)),(224,(.83,-5.88,2.22),(-.96,-.13,2.1)),(225,(.38,-10.46,2.23),(0,-.19,1.93)),(252,(-.32,-10.6,2.18),(0,-.22,1.92))]:
 loc(cam,f,*p);loc(focus,f,*point)
for f,n in [(1,'Three apples'),(50,'One loaf'),(83,'Offer'),(134,'No'),(154,'Baker'),(190,'Reaction'),(225,'Trade diagram')]:s.timeline_markers.new(n,frame=f)
C=coll('06 • Street and costume')
box(None,(0,-.15,-1.63),(15,15,.1),brass)
box(None,(1.6,-.26,-.79),(1.6,.45,.8),wood)
for j in range(16):box(None,(.096+j*.198,-.749,-.78),(.096,.027,.8),wood if j%2 else oak,.015)
box(None,(1.59,-.808,.06),(1.613,.055,.064),oak)
for i in [-1,1]:
 bone('Shin',farmer,(i*.226,0,.1),(i*.263,0,-1.44),.145,skin)
 ball(farmer,(i*.263,-.09,-1.45),(.166,.275,.085),brown)
 for z in [-1.37,-1.29]:hoop(farmer,(i*.26,0,z),.15,.146,brown,.025)
lathe(farmer,[(-.472,.521,.451),(-.44,.589,.502),(.05,.52,.456),(.51,.485,.424)],teal)
for z in [-.403,-.335]:hoop(farmer,(0,0,z),.583,.496,gold,.012)
hoop(farmer,(0,0,.45),.498,.441,brown,.073)
box(farmer,(0,-.441,.452),(.116,.052,.094),brass)
box(farmer,(-.487,-.187,.301),(.145,.116,.178),brown,.06)
box(farmer,(-.487,-.24,.371),(.149,.105,.107),wood,.05)
ball(farmer,(-.486,-.356,.31),.035,gold)
for j in range(12):
 for k in range(8):
  box(None,(-4.81+.794*j+.315*(k%2),-1.61+k*.66,-1.525),(.387,.318,.04),random.choice([brass,wall,wall,cream]),.03)
for j in range(5):
 box(None,(1.4+j*.62,2.15,4.63),(.33,.27,.74),brick)
box(None,(1.53,1.9,4.15),(2.069,.45,.097),wood)
for i in range(38):
 ball(None,(R(-.57,2.34),R(.82,1.32),R(3.77,4.1)),R(.06,.139),pink if i%3 else leaf,N=9)
for j in range(28):
 x=R(-3.1,-1.55)
 ball(None,(x,3.41,R(-1.11,1.47)),R(.22,.51),leaf,N=9)
for f in [1,27,55,82,102,124,151,178,203,221,248]:
 rot(farmer,f,0,0,.74+.051*sin(f*.1))
# The baker's refusal stops just outside the line of the nose
for f in [132,141,158,183,200,225,252]:
 loc(hand,f,.062,-.83,1.77+.035*cos(.14*f))
for f,p,t in [(1,(-.6,-3.83,2.54),(-.66,-1,1.32)),(49,(.04,-4.62,2.24),(-.55,-.88,1.4)),(154,(-1.08,-6.65,2.17),(.72,-.16,2.13)),(189,(-.79,-6.33,2.19),(.822,-.11,2.13))]:
 loc(cam,f,*p);loc(focus,f,*t)
s.frame_set(93);s.render.filepath='//frames/'
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Apple-Market.blend'),compress=True)
for f in [10,58,104,144,162,207,242]:
 s.frame_set(f);s.render.filepath=os.path.abspath('test%d.png'%f);s.render.resolution_percentage=25;b.ops.render.render(write_still=True)
