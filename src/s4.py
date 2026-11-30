# Nocturne (dark mode): amber flacon lit from within, rose light orb, a drooping vine of beads
import sys; sys.path.insert(0,'.')
from lib import *
mode, scale, spp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sc = reset(); world(hexc('#2c3350'), .10)
OX = .26 if mode=='poster' else 1.02

bg = solid('bg',hexc('#232536'),rough=.8,color2=hexc('#1d1f2c'),noise_scale=.7)
quad('wall',(0,4.4,2.5),26,16,bg)
flr = solid('flr',hexc('#16171f'),rough=.2,spec=.6)
quad('flr',(0,0,0),26,14,flr,rot=(0,0,0))

# soft rose/violet orb in the distance
m,nt,o=new_mat('orb'); N,L=nt.nodes,nt.links
uv=N.new('ShaderNodeUVMap'); ds=N.new('ShaderNodeVectorMath'); ds.operation='DISTANCE'; ds.inputs[1].default_value=(.5,.5,0)
L.new(uv.outputs[0],ds.inputs[0])
rp=N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation='B_SPLINE'
st=[(0,'#f4aca6'),(.12,'#cf86a4'),(.20,'#6d5088'),(.29,'#25233f'),(.37,'#000000'),(.43,'#000000'),(.5,'#000000')]
e=rp.color_ramp.elements
while len(e)<len(st): e.new(.5)
for el,(p,c) in zip(e,st): el.position=p
for el,(p,c) in zip(e,st): el.color=(*hexc(c),1)
L.new(ds.outputs['Value'],rp.inputs[0])
em=N.new('ShaderNodeEmission'); em.inputs[1].default_value=.55; L.new(rp.outputs[0],em.inputs[0])
tr=N.new('ShaderNodeBsdfTransparent'); add=N.new('ShaderNodeAddShader')
L.new(em.outputs[0],add.inputs[0]); L.new(tr.outputs[0],add.inputs[1]); L.new(add.outputs[0],o.inputs[0])
quad('orb',(OX+.75,3.4,1.75),5.6,5.6,m)

gm=glass('g',(1,1,1),ior=1.5,shadow=(.95,.94,.96))
amber=glass('am',(1,1,1),ior=1.36,absorb=hexc('#ef8a2c'), density=3.4,shadow=(1,.72,.42),shadow_mix=.95)
violet=glass('vi',(1,1,1),ior=1.36,absorb=hexc('#a59ae6'),density=1.8,shadow=(.78,.74,1),shadow_mix=.95)
blk=solid('blk',hexc('#17161c'),rough=.25,coat=.5)
gold=solid('gold',(.95,.74,.50),rough=.2,metallic=1)

# hero: wide low-shouldered flacon
obs,top=bottle(.36,.20,4.2,1.02,.034,.13,.07,.09,.07,gm,amber,fill=.80,fil=.20)
cap=loft('cap',fillet_profile([(.01,.01,2,top-.04,0),(.145,.145,3,top-.04,.015),(.165,.165,3,top+.27,.03),(.01,.01,2,top+.27,0)]),blk)
ring=lathe('ring',[(.02,top-.075,0),(.118,top-.075,.006),(.118,top-.04,.006),(.02,top-.04,0)],gold)
tube=tube_path('dip',[(0,0,top-.02),(.005,0,.7),(.03,0,.35),(.08,0,.16)],.008,glass('dip',(1,1,1),rough=.04,ior=1.2))
join_parent(obs+[cap,ring,tube],(OX,0,0),(0,0,math.radians(-13)))
# slim companion behind, softened by depth of field
o2,t2=bottle(.15,.15,2,1.42,.026,.10,.05,.08,.06,gm,violet,fill=.84,fil=.09)
c2=lathe('c2',[(.01,t2-.05,0),(.10,t2-.05,.012),(.10,t2+.24,.02),(.01,t2+.24,0)],blk)
join_parent(o2+[c2],(OX+.66,1.05,0))

# vine of beads bowing over the cap
sm=solid('stem',hexc('#6f8f5c'),rough=.45,sss=.15,sss_color=(.4,1,.2),color2=hexc('#87a06a'),noise_scale=6,bump=.2)
A=[(OX+.56,-.18,0),(OX+.54,-.18,.55),(OX+.66,-.18,1.1),(OX+.46,-.18,1.66),(OX+.06,-.17,2.02),(OX-.40,-.16,1.90),(OX-.64,-.15,1.46),(OX-.62,-.15,1.16)]
tube_path('stem',A,.0125,sm,taper=[1.35,1.25,1.1,1,.85,.7,.55,.4])
wp=petal_mat('bell',hexc('#dfe6c4'),hexc('#fdf8f4'),transl=.48,vein=.25,rough=.42)
bd=solid('bead',hexc('#8ea96c'),rough=.35,sss=.2,sss_color=(.5,1,.2),color2=hexc('#b9c48c'),noise_scale=9)
rnd=random.Random(7)
ts=[.50,.565,.63,.695,.755,.81,.86,.905,.945,.98]
for i,t in enumerate(ts):
    P=Vector(nurbs_eval(A,t)); side=-1 if i%2 else 1
    k=1-i*.068
    E=P+Vector((.035*side*k,-.05-.02*rnd.random(),-.105*k))
    tube_path('ped',[tuple(P),tuple(P+Vector((.03*side*k,-.03,.012))),tuple(E+Vector((0,0,.04))),tuple(E)],.0042,sm)
    if i<6:   # open bells
        r=[]
        for q in range(6):
            p=petal(.215*k,.074*k,wp,curl0=.42,curl1=.55 if i<4 else .1,cup=.55,wide=.58,point=1.0,seed=400+i*10+q,nu=24,nv=14)
            p.rotation_euler=(0,0,q*math.pi/3+rnd.uniform(-.05,.05)); r.append(p)
        ob=join_parent(r); orient_z(ob,(.18*side,-.22,-1),E,roll=rnd.uniform(0,1))
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=.046*k+.006,location=E)
        s=bpy.context.object; s.scale=(1,1,1.18); s.data.materials.append(bd); bpy.ops.object.shade_smooth()
lf=leaf_mat('lf',hexc('#4f7050'),hexc('#7f9c6c'))
for (Lg,Wd,a,c0,x) in [(1.15,.135,.35,.20,.60),(.86,.115,-.5,.34,.66)]:
    p=petal(Lg,Wd,lf,curl0=c0,curl1=.75,cup=.45,wide=.48,point=1.25,ruffle=.08,seed=int(Lg*50)); p.location=(OX+x,-.02,0); p.rotation_euler=(0,0,a)

# split fig-like plum: dark fruit catching a rim of light
pl=solid('plum',hexc('#3c2444'),rough=.32,sss=.05,color2=hexc('#6b4a78'),noise_scale=3.5,bump=.08,coat=.2)
def plum(x,y,r,rot):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=48,radius=r)
    s=bpy.context.object; s.data.materials.append(pl); bpy.ops.object.shade_smooth()
    for v in s.data.vertices:
        a=math.atan2(v.co.y,v.co.x); g=math.exp(-(a/.20)**2); hgt=max(0,1-(v.co.z/r)**2)
        f=1-.085*g*hgt**.4-.16*math.exp(-((v.co.x**2+v.co.y**2)/(r*.28)**2))*(v.co.z>0)
        v.co=Vector((v.co.x*f,v.co.y*f,v.co.z*f*.96))
    s.location=(x,y,r*.93); s.rotation_euler=(.12,.2,rot)
    t=tube_path('ps',[(0,0,r*.80),(.01,0,r*1.02),(.04,0,r*1.28)],.0085,solid('ps',hexc('#5b4636'),rough=.8)); t.parent=s
plum(OX-.56,-.34,.185,-1.9); plum(OX-.80,-.02,.165,-.6)
droplets(glass('dr',(1,1,1),ior=1.33),9,((OX-.4,OX+.5),(-.95,-.5)),seed=3,rmin=.006,rmax=.018)

# light: amber core from behind, rose rim, cool fill
gl=emission_gradient('glow',[(0,hexc('#ffc98a')),(.13,hexc('#ee9448')),(.22,hexc('#8a4128')),(.30,hexc('#2a120c')),(.37,(0,0,0)),(.43,(0,0,0)),(.5,(0,0,0))],2.5,radial=(.5,.5))
nt2=gl.node_tree; em2=[n for n in nt2.nodes if n.type=='EMISSION'][0]; o2_=[n for n in nt2.nodes if n.type=='OUTPUT_MATERIAL'][0]
t2_=nt2.nodes.new('ShaderNodeBsdfTransparent'); a2_=nt2.nodes.new('ShaderNodeAddShader')
nt2.links.new(em2.outputs[0],a2_.inputs[0]); nt2.links.new(t2_.outputs[0],a2_.inputs[1]); nt2.links.new(a2_.outputs[0],o2_.inputs[0])
quad('glow',(OX+.02,.62,.56),2.7,2.5,gl)
area((OX+2.3,1.5,2.0),(OX,0,.9),.9,62,hexc('#ffb3c8'),size_y=2.4)
area((OX-2.5,.9,3.1),(OX,0,1.0),.7,46,hexc('#a9b8ff'),size_y=2.6)
area((OX-1.6,-3.2,3.6),(OX,0,1.5),1.1,95,hexc('#ffe9dc'))

if mode=='poster':
    camera((.06,-8.0,1.36),(.06,0,1.36),lens=54,focus=(OX,-.15,1),fstop=.17)
    render(out,1200,1500,spp,scale,.55)
else:
    camera((0.0,-8.0,1.22),(0.0,0,1.06),lens=74,focus=(OX,-.15,1),fstop=.15)
    render(out,1416,896,spp,scale,.55)
