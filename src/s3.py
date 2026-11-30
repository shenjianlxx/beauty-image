# Iris Mist: a skyline of vessels behind reeded/frosted glass, prismatic dream light, one orchid-like spray in front
import sys; sys.path.insert(0,'.')
from lib import *
mode, scale, spp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sc = reset(); world(hexc('#dfe3f6'), .35)
OX = .22 if mode=='poster' else .84

# dreamy colour field (real light source behind the glass)
m,nt,o = new_mat('dream'); N,L = nt.nodes,nt.links
uv=N.new('ShaderNodeUVMap')
n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=1.5; n1.inputs['Detail'].default_value=.6; n1.inputs['Distortion'].default_value=1.1
L.new(uv.outputs[0],n1.inputs['Vector'])
sp=N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0],sp.inputs[0])
ad=N.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.55; L.new(sp.outputs['X'],ad.inputs[0])
ml=N.new('ShaderNodeMath'); ml.operation='MULTIPLY'; ml.inputs[1].default_value=.62; L.new(n1.outputs[0],ml.inputs[0]); L.new(ml.outputs[0],ad.inputs[2])
rp=N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation='EASE'
stops=[(.14,'#a59be6'),(.30,'#c6d2fa'),(.43,'#f4ecf2'),(.52,'#ffc59a'),(.60,'#f593b4'),(.70,'#8f84ee'),(.81,'#6fb0f0'),(.93,'#8fe3d6')]
e=rp.color_ramp.elements
while len(e)<len(stops): e.new(.5)
for el,(p,c) in zip(e,stops): el.position=p
for el,(p,c) in zip(e,stops): el.color=(*hexc(c),1)
L.new(ad.outputs[0],rp.inputs[0])
em=N.new('ShaderNodeEmission'); em.inputs[1].default_value=1.75
L.new(rp.outputs[0],em.inputs[0]); L.new(em.outputs[0],o.inputs[0])
quad('dream',(OX*.4,4.2,2.0),13,8.4,m)

tbl = solid('tbl',hexc('#e6e4ee'),rough=.22,spec=.6)
quad('tbl',(0,0,0),20,9,tbl,rot=(0,0,0))

gm = glass('g',(1,1,1),ior=1.5,shadow=(.96,.96,.99),film=420)
def liq(c,d): return glass('l',(1,1,1),ior=1.36,absorb=hexc(c),density=d,shadow=(.95,.93,.97))
capw = solid('cw',hexc('#f3f1f5'),rough=.3,coat=.3)
silver = solid('sv',(.88,.88,.93),rough=.16,metallic=1)

# hero: soft-arched flacon in front of the screen, sharp
obs,top = bottle(.30,.19,2.9,.98,.030,.12,.11,.085,.08,gm,liq('#e58fb4',2.1),fill=.80,fil=.30)
sph=[]
bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=.165,location=(0,0,top+.17))
s=bpy.context.object; s.data.materials.append(gm); bpy.ops.object.shade_smooth(); sph.append(s)
ring=lathe('ring',[(.02,top-.07,0),(.108,top-.07,.008),(.108,top+.012,.008),(.02,top+.012,0)],silver)
join_parent(obs+sph+[ring],(OX+.30,-.95,0),(0,0,math.radians(14)))

# vessels behind the screen become soft colour
def simple(x,y,a,b,n,h,c,d,caph,capr,mat=capw):
    ob,t=bottle(a,b,n,h,.028,.10,.05,.08,.06,gm,liq(c,d),fill=.86,fil=.09)
    cp=lathe('cp',[(.01,t-.05,0),(capr,t-.05,.015),(capr,t-.05+caph,.02),(.01,t-.05+caph,0)],mat)
    join_parent(ob+[cp],(x,y,0),(0,0,.2))
simple(OX-.28,.40,.16,.16,2,1.55,'#8fb4e0',5.0,.32,.105)
simple(OX+.16,.55,.27,.18,6,.82,'#f0a98e',4.6,.22,.12)
simple(OX+.78,.45,.17,.15,5,1.25,'#a99ae0',5.0,.36,.11)
simple(OX+1.10,.95,.24,.20,2.4,.62,'#93d3c8',4.2,.20,.12)

# reeded frosted screen
m2,nt,o=new_mat('reed'); N,L=nt.nodes,nt.links
g=principled(nt,Base_Color=(.99,.99,1),Roughness=.17,IOR=1.45,Transmission_Weight=1)
tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.95,.95,.98,1)
lp=N.new('ShaderNodeLightPath'); mx=N.new('ShaderNodeMixShader')
L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); L.new(g.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0])
W,Hh,pitch,amp=2.7,5.2,.105,.016
nx=int(W/pitch*16); V=[];F=[]
cx=OX+.80
for side in (0,1):
    for i in range(nx+1):
        x=-W/2+W*i/nx
        y=(-.045-amp*abs(math.sin(math.pi*x/pitch))) if side==0 else .0
        V+=[(cx+x,y,.0),(cx+x,y,Hh)]
o1=2*(nx+1)
for i in range(nx):
    F.append((2*i,2*i+2,2*i+3,2*i+1)); F.append((o1+2*i,o1+2*i+1,o1+2*i+3,o1+2*i+2))
    F.append((2*i,o1+2*i,o1+2*i+2,2*i+2)); F.append((2*i+1,2*i+3,o1+2*i+3,o1+2*i+1))
F.append((0,1,o1+1,o1)); F.append((2*nx,o1+2*nx,o1+2*nx+1,2*nx+1))
pn=mesh_obj('reed',V,F,m2); fix_normals(pn)

# orchid spray arching over the hero, reaching its stopper height
sm=solid('stem',hexc('#86a06e'),rough=.5,sss=.12,sss_color=(.4,1,.2),color2=hexc('#a3ae84'),noise_scale=6,bump=.2)
A=[(OX+.86,-1.0,.0),(OX+.84,-1.02,.5),(OX+.95,-1.04,1.05),(OX+.80,-1.06,1.80),(OX+.34,-1.08,2.28),(OX-.30,-1.10,2.16),(OX-.56,-1.12,1.80)]
tube_path('stem',A,.0115,sm,taper=[1.3,1.2,1.1,1,.85,.65,.45])
pk=petal_mat('orc',hexc('#e3a9cb'),hexc('#fbf2f6'),transl=.45,vein=.35,rough=.45)
lip=petal_mat('lip',hexc('#e8b04e'),hexc('#d98ab8'),transl=.4,vein=.4,rough=.4)
rnd=random.Random(4)
def orchid(scale_,seed):
    r=[]
    for (a,Lg,Wd) in [(0,.22,.085),(2*math.pi/3,.21,.08),(-2*math.pi/3,.21,.08)]:
        p=petal(Lg,Wd,pk,curl0=1.18,curl1=.25,cup=.2,wide=.55,point=.85,ruffle=.1,seed=seed+int(a*9)); p.rotation_euler=(0,0,a); r.append(p)
    for a in (math.pi/2*.93,-math.pi/2*.93):
        p=petal(.215,.135,pk,curl0=1.08,curl1=.22,cup=.14,wide=.62,point=.65,ruffle=.14,seed=seed+50+int(a*9)); p.rotation_euler=(0,0,a); p.location=(0,0,.008); r.append(p)
    p=petal(.12,.055,lip,curl0=.55,curl1=1.3,cup=.7,wide=.6,point=.8,ruffle=.25,seed=seed+99); p.rotation_euler=(0,0,math.pi); p.location=(0,0,.012); r.append(p)
    c=lathe('col',[(.004,0,0),(.016,.01,.01),(.014,.045,.01),(.003,.052,0)],solid('col',hexc('#f7e7ee'),rough=.4),N=32); r.append(c)
    return join_parent(r,scale=scale_)
for i,(t,sc_,dx) in enumerate([(.60,1.22,(-.25,-.9,.15)),(.74,1.08,(.1,-.95,-.1)),(.87,.88,(-.45,-.85,-.15))]):
    P=nurbs_eval(A,t); d=Vector(dx).normalized(); E=Vector(P)+d*.10+Vector((0,0,-.10))
    tube_path('ped',[tuple(P),tuple(Vector(P)+Vector((0,-.02,-.05))),tuple(E)],.0055,sm)
    ob=orchid(sc_,10*i+3); orient_z(ob,d,E,roll=-math.pi/2+rnd.uniform(-.25,.25))
budm=petal_mat('budm',hexc('#b9c28e'),hexc('#eccbdb'),transl=.2,vein=.3)
bm2=solid('bm',hexc('#dcc3c9'),rough=.45,sss=.2,color2=hexc('#bac39a'),noise_scale=7)
for t,r_ in [(.93,.030),(.97,.023),(.999,.016)]:
    P=nurbs_eval(A,t); b=lathe('b',[(.003,-r_,0),(r_*.85,-r_*.4,r_*.5),(r_*.8,r_*.7,r_*.6),(.002,r_*1.5,0)],bm2,N=32)
    b.location=(P[0],P[1]-.01,P[2]-.035); b.rotation_euler=(.4,rnd.uniform(-.3,.3),0); b.scale=(1,1,-1)

# solid glass block throws the rainbow edge
bk=loft('block',fillet_profile([(.17,.17,9,0,0),(.2,.2,9,0,.02),(.2,.2,9,.21,.02),(.17,.17,9,.21,0)]),glass('bk',(1,1,1),ior=1.52,film=560,shadow=(.97,.97,1)))
bk.location=(OX-.42,-1.28,0); bk.rotation_euler=(0,0,.62)

area((-3.6,-3.4,3.2),(OX,-.6,.8),2.2,85,hexc('#fff1ea'))
area((3.4,-2.6,2.4),(OX,-.6,.9),1.4,55,hexc('#e4e8ff'),size_y=3)
area((0,-2,5.4),(OX,0,.5),3.5,60,hexc('#f1edff'))

if mode=='poster':
    camera((.08,-8.0,1.56),(.08,0,1.42),lens=52,focus=(OX+.2,-1.05,1),fstop=.22)
    render(out,1200,1500,spp,scale,0.0)
else:
    camera((0.05,-8.0,1.36),(0.05,0,1.10),lens=72,focus=(OX+.2,-1.05,1),fstop=.20)
    render(out,1416,896,spp,scale,0.0)
