# Still Water: tiled pool room, arch of light, bottle standing in shallow water, floating magnolia
import sys; sys.path.insert(0,'.')
from lib import *
mode, scale, spp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sc = reset(); world(hexc('#b4c2e4'), .30)

def tile_mat(name, c1, c2, grout, s, rough=.18):
    m,nt,o = new_mat(name); N,L = nt.nodes,nt.links
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(s,s,s); L.new(tc.outputs['UV'],mp.inputs[0])
    b = N.new('ShaderNodeTexBrick'); b.offset=0; b.squash=1
    b.inputs['Color1'].default_value=(*c1,1); b.inputs['Color2'].default_value=(*c2,1); b.inputs['Mortar'].default_value=(*grout,1)
    b.inputs['Scale'].default_value=1; b.inputs['Mortar Size'].default_value=.016; b.inputs['Mortar Smooth'].default_value=.35
    b.inputs['Brick Width'].default_value=1; b.inputs['Row Height'].default_value=1
    L.new(mp.outputs[0],b.inputs['Vector'])
    p = principled(nt, Roughness=rough, Specular_IOR_Level=.5)
    L.new(b.outputs['Color'],p.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.02
    L.new(b.outputs['Fac'],bp.inputs['Height'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.3; L.new(mp.outputs[0],nz.inputs['Vector'])
    b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.10; b2.inputs['Distance'].default_value=.1
    L.new(nz.outputs[0],b2.inputs['Height']); L.new(bp.outputs[0],b2.inputs['Normal'])
    L.new(b2.outputs[0],p.inputs['Normal']); L.new(p.outputs[0],o.inputs['Surface']); return m

wall = tile_mat('wall', hexc('#bcc7e0'), hexc('#c6cfe4'), hexc('#e3e7f0'), 1.0)
floor = tile_mat('floor', hexc('#b3c6dc'), hexc('#bccde0'), hexc('#dfe8ef'), 1.0)
plaster = solid('plaster', hexc('#dfe1ea'), rough=.7)

T=.46  # tile size
WY=4.6 # wall distance
# wall with arched opening (polygon mesh, UV in tile units)
def wall_arch(cx, r, spring, zb=-.4, zt=6, x0=-9, x1=9, depth=.9):
    V=[];F=[];n=48
    arc=[(cx-r*math.cos(t), spring+r*math.sin(t)) for t in np.linspace(0,math.pi,n+1)]
    inner=[(cx-r,zb)]+arc+[(cx+r,zb)]
    outer=[(cx-r,zb)]+[(x, zt) for x,_ in arc]+[(cx+r,zb)]
    def add(poly):
        s=len(V); V.extend([(x,WY,z) for x,z in poly]); F.append(tuple(range(s,s+len(poly))))
    add([(x0,zb),(cx-r,zb),(cx-r,zt),(x0,zt)]); add([(cx+r,zb),(x1,zb),(x1,zt),(cx+r,zt)])
    for i in range(n): add([arc[i],arc[i+1],(arc[i+1][0],zt),(arc[i][0],zt)])
    mesh_obj('wall',V,F,wall,uvs=[(v[0]/T,v[2]/T) for v in V],smooth=False)
    V2=[];F2=[]
    for x,z in inner: V2+= [(x,WY,z),(x,WY+depth,z)]
    for i in range(len(inner)-1): F2.append((2*i,2*i+1,2*i+3,2*i+2))
    mesh_obj('reveal',V2,F2,plaster)
AX = -.25 if mode=='poster' else 1.75
wall_arch(AX, .95, 1.55)
sky = emission_gradient('sky', [(0,hexc('#fbe9dc')),(.32,hexc('#f3e6ee')),(.62,hexc('#d5d9f2')),(1,hexc('#b4c4ea'))], 2.1, axis='Y')
quad('sky', (AX, WY+2.4, 2.1), 9, 5.4, sky)
quad('floor', (0,1,-.16), 22, 12, floor, rot=(0,0,0))
fl=bpy.data.objects['floor']
for li in fl.data.uv_layers[0].data: li.uv=(li.uv[0]*22/T, li.uv[1]*12/T)

# water
m,nt,o = new_mat('water'); N,L=nt.nodes,nt.links
g = principled(nt, Base_Color=(.95,.985,1), Roughness=.012, IOR=1.33, Transmission_Weight=1)
tc=N.new('ShaderNodeTexCoord')
mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.0,1.7,1); L.new(tc.outputs['Object'],mp.inputs[0])
nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.5; nz.inputs['Detail'].default_value=2.2; nz.inputs['Distortion'].default_value=.5
L.new(mp.outputs[0],nz.inputs['Vector'])
bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.16; bp.inputs['Distance'].default_value=.10
L.new(nz.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],g.inputs['Normal'])
tr=N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.9,.95,.98,1)
lp=N.new('ShaderNodeLightPath'); mx=N.new('ShaderNodeMixShader')
L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); L.new(g.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],o.inputs[0])
quad('water',(0,1,0),22,12,m,rot=(0,0,0))

# bottle: rounded shoulders, faceted-glass stopper
gm = glass('g', (.985,.995,1), ior=1.48, shadow=(.95,.97,1))
lm = glass('l', (1,1,1), ior=1.36, absorb=hexc('#93b6d8'), density=1.7)
BX,BY = (.62,0) if mode=='poster' else (1.16,0)
obs,top = bottle(.40,.22,3.2,.86,.032,.12,.10,.095,.11,gm,lm,fill=.80,fil=.26)
collar = lathe('collar',[(.02,top-.10,0),(.118,top-.10,.01),(.118,top+.005,.01),(.02,top+.005,0)], solid('silver',(.86,.88,.92),rough=.2,metallic=1))
stop = lathe('stop',[(.02,top+.005,0),(.075,top+.005,.01),(.06,top+.045,.02),(.165,top+.10,.05),(.175,top+.18,.05),(.10,top+.245,.04),(.01,top+.25,0)], gm)
tube = tube_path('dip',[(0,0,top-.02),(0.005,0,.6),(.03,0,.3),(.07,0,.15)],.0085,glass('dip',(1,1,1),rough=.05,ior=1.2))
join_parent(obs+[collar,stop,tube],(BX,BY,-.155),(0,0,math.radians(-9)))

# floating magnolia
pm = petal_mat('mag', hexc('#e9c9d6'), hexc('#fdfbf7'), transl=.36, vein=.22, rough=.42)
fm = solid('fil',hexc('#f1e6c2'),rough=.6); am=solid('an',hexc('#d9a96a'),rough=.7)
cone = lathe('cone',[(.01,0,0),(.045,.01,.02),(.04,.10,.02),(.012,.165,.01)], solid('cone',hexc('#b9c48a'),rough=.6,bump=.8))
st = stamens(34,.085,fm,am,spread=1.15,r=.004,anther=.0085)
fl1 = flower([dict(n=6,L=.50,W=.175,curl0=1.15,curl1=-.55,cup=.42,wide=.62,point=.9,ruffle=.12),
              dict(n=4,L=.45,W=.175,curl0=.62,curl1=-.42,cup=.50,wide=.62,point=.9,ruffle=.12),
              ], pm, seed=4, center=[cone]+st)
FX,FY = (-.22,-.42) if mode=='poster' else (.42,-.55)
join_parent(fl1,(FX,FY,.035),(math.radians(20),math.radians(6),.5),1.12)
# loose petals
for i,(x,y,a,s) in enumerate([(-.75,-.35,2.2,.8),(.28,-1.25,.4,.7),(1.35,.95,1.2,.7)] if mode=='poster' else [(-.35,-.2,2.2,.8),(1.95,.5,.4,.75)]):
    p=petal(.36,.15,pm,curl0=1.57,curl1=-.3,cup=.35,wide=.62,seed=70+i,ruffle=.1)
    p.location=(x,y,.012); p.rotation_euler=(0,0,a); p.scale=(s,)*3
LGT=(-6.5,-5.2,7.6)
PX = 0 if mode=='poster' else -.55
frond_shadow(LGT,(-2.3+PX,WY,3.15),.80,2.7,angle=.42,seed=3)
frond_shadow(LGT,(-2.6+PX,WY,2.15),.80,2.1,angle=.10,seed=5)
frond_shadow(LGT,(1.0 if mode=='poster' else -.6,WY,3.7),.80,2.2,angle=.75,seed=8)
spot((-6.5,-5.2,7.6),(.6,2.4,.6),9000,hexc('#ffe9d2'),radius=.28,angle=66,blend=.6)
area((3.6,-1.2,2.6),(BX,0,.4),1.5,44,hexc('#eaf0ff'),size_y=3)
area((-3.2,-2.6,2.4),(BX,0,.5),2.2,42,hexc('#f2e6ff'))
area((0,-1,6.5),(0,1.5,0),6,95,hexc('#e9eeff'))

if mode=='poster':
    camera((.12,-7.2,1.42),(.12,0,.98),lens=50,focus=(BX,-.1,.5),fstop=.34)
    render(out,1200,1500,spp,scale,.15)
else:
    camera((0.0,-7.0,1.28),(0.0,0,.76),lens=72,focus=(BX,-.1,.5),fstop=.30)
    render(out,1416,896,spp,scale,.15)
