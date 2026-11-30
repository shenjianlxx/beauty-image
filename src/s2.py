# The Vine: tall square flacon, poppy stem arching to the bottle's height, pear, dappled light
import sys; sys.path.insert(0,'.')
from lib import *
mode, scale, spp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sc = reset(); world(hexc('#dfe2ee'), .32)
OX = .20 if mode=='poster' else .88   # group offset keeps the left side empty

bg = solid('bg', hexc('#b9c2da'), rough=.85, color2=hexc('#c9cde0'), noise_scale=.5)
sweep_floor(bg, back=4.2, r=2.6)

gm = glass('g', (1,1,1), ior=1.5, shadow=(.96,.97,.96))
lm = glass('l', (1,1,1), ior=1.36, absorb=hexc('#ead75e'), density=2.6, shadow=(.97,.94,.78))
# tall flacon
obs,top = bottle(.235,.205,7,1.30,.030,.13,.035,.098,.07,gm,lm,fill=.82,fil=.07)
cap = loft('cap',fillet_profile([(.01,.01,2,top-.035,0),(.135,.135,2,top-.035,.012),(.135,.135,2,top+.30,.022),(.01,.01,2,top+.30,0)]),
           solid('cap',hexc('#e9e7ee'),rough=.28,coat=.35))
ring = lathe('ring',[(.02,top-.075,0),(.128,top-.075,.006),(.128,top-.035,.006),(.02,top-.035,0)],solid('ring',(.85,.80,.70),rough=.18,metallic=1))
tube = tube_path('dip',[(0,0,top-.02),(0.004,0,.9),(.02,0,.5),(.06,0,.16)],.008,glass('dip',(1,1,1),rough=.04,ior=1.2))
join_parent(obs+[cap,ring,tube],(OX,0,0),(0,0,math.radians(24)))

# small frosted companion with dropper
fr = glass('fr', (.98,.985,1), rough=.22, ior=1.46, shadow=(.9,.92,.96))
lm2 = glass('l2', (1,1,1), ior=1.36, absorb=hexc('#9d94e0'), density=4.2, shadow=(.88,.87,.97))
o2,t2 = bottle(.185,.185,2,.46,.022,.07,.085,.085,.06,fr,lm2,fill=.74,fil=.10)
c2 = lathe('c2',[(.01,t2-.05,0),(.105,t2-.05,.01),(.105,t2+.075,.015),(.052,t2+.085,.01),(.056,t2+.16,.03),(.045,t2+.25,.04),(.005,t2+.262,0)],
           solid('c2',hexc('#f1f0f4'),rough=.45,sss=.15))
join_parent(o2+[c2],(OX-.60,-.28,0),(0,0,0))

# pear
pm_ = solid('pear',hexc('#b9c07a'),rough=.38,sss=.12,sss_color=(.8,1,.3),color2=hexc('#d3cf8f'),noise_scale=3.2,bump=.10,coat=.15)
pr = pear(pm_, solid('pst',hexc('#6b5540'),rough=.8,bump=.6), h=.58)
join_parent(pr,(OX+.66,-.22,0),(math.radians(3),math.radians(5),math.radians(200)))

# poppy stems: one tall S-curve that rises beside the flacon and leans over its cap, with a nodding bud
sm = solid('stem',hexc('#7f9a66'),rough=.5,sss=.15,sss_color=(.4,1,.2),color2=hexc('#93a873'),noise_scale=5,bump=.25)
H=top+.30
def stem(pts, r=.0135):
    n=len(pts); return tube_path('stem',pts,r,sm,taper=[1.25-.55*i/(n-1) for i in range(n)])
A=[(OX+.36,-.10,0.0),(OX+.34,-.10,.45),(OX+.46,-.09,.95),(OX+.28,-.07,1.45),(OX+.16,-.04,1.86),(OX-.06,-.02,2.26),(OX-.42,-.02,2.28),(OX-.50,-.02,2.05)]
stem(A)
tipA=nurbs_eval(A,1); dA=tipA-nurbs_eval(A,.97)
budm = solid('bud',hexc('#7c9266'),rough=.55,color2=hexc('#a0ad80'),noise_scale=14,bump=.7,sss=.1)
bud = lathe('bud',[(.012,-.01,0),(.055,.02,.03),(.074,.10,.05),(.046,.19,.04),(.008,.215,0)],budm,N=48)
pk = petal_mat('pk',hexc('#f3c9c6'),hexc('#fbe6df'),transl=.58,vein=.4,crinkle=.22,rough=.55)
g1=[bud]
for k in range(3):
    q=petal(.17,.05,pk,curl0=.22,curl1=-.15,cup=.5,wide=.62,seed=k,ruffle=.4); q.location=(.0,0,.10); q.rotation_euler=(0,0,k*2.1+.4); g1.append(q)
e=join_parent(g1); orient_z(e,dA,tipA)
# open poppy on a lower, opposite curve
B=[(OX+.40,.02,0),(OX+.52,.02,.4),(OX+.50,.02,.85),(OX+.66,.02,1.2),(OX+.86,0,1.46),(OX+.92,-.03,1.60)]
stem(B,.0125)
tipB=nurbs_eval(B,1)
fm=solid('f',hexc('#eadf9b'),rough=.6); am=solid('a',hexc('#d8b45c'),rough=.7)
pod=lathe('pod',[(.008,0,0),(.03,.01,.01),(.036,.055,.015),(.042,.064,.004),(.005,.072,0)],solid('pod',hexc('#a9ba78'),rough=.6,bump=.5),N=48)
fl=flower([dict(n=3,L=.36,W=.27,curl0=1.02,curl1=-.32,cup=.22,wide=.70,point=.62,ruffle=.34,crease=.07,r0=.012),
           dict(n=3,L=.33,W=.25,curl0=.72,curl1=-.22,cup=.26,wide=.70,point=.62,ruffle=.34,crease=.08,r0=.01)],
          pk,seed=9,center=[pod]+stamens(48,.105,fm,am,spread=1.1,r=.0028,anther=.0085))
e=join_parent(fl); orient_z(e,(-.28,-.62,.75),tipB,roll=.6)
# leaves at the base
lf=leaf_mat('lf',hexc('#7f9a6a'),hexc('#9fb283'))
for (t,a,L_) in [(.16,2.6,.34),(.30,-.4,.28)]:
    p=petal(L_,.035,lf,curl0=.5,curl1=1.0,cup=.4,wide=.4,point=1.7,ruffle=.5,seed=int(t*100))
    p.location=nurbs_eval(A,t); p.rotation_euler=(0,0,a)
# fallen petal + water drops
q=petal(.30,.2,pk,curl0=1.5,curl1=-.35,cup=.25,wide=.68,point=.65,ruffle=.3,crease=.15,seed=31); q.location=(OX-.30,-.95,.02); q.rotation_euler=(0,0,2.5)
droplets(glass('dr',(1,1,1),ior=1.33),12,((OX-.75,OX+.5),(-.95,-.55)),seed=8,rmin=.006,rmax=.02)
# out-of-focus foreground blossom
fg=flower([dict(n=5,L=.30,W=.2,curl0=.9,curl1=-.2,cup=.25,wide=.7,point=.65,ruffle=.3,crease=.1)],pk,seed=21)
join_parent(fg,(OX+.62,-3.35,.34) if mode=='poster' else (OX+.72,-3.0,.22),(.5,-.5,0),.8)

LGT=(-7.6,-5.6,5.6)
frond_shadow(LGT,(OX+.1,3.6,2.75),.80,3.0,angle=.25,seed=3)
frond_shadow(LGT,(OX-2.0,3.3,1.7),.80,2.4,angle=-.15,seed=6)
frond_shadow(LGT,(OX-1.6,.2,.0),.78,1.9,angle=.55,seed=9)
spot((-7.6,-5.6,5.6),(OX-.2,1.2,.95),12500,hexc('#ffe6cb'),radius=.26,angle=72,blend=.5)
area((1.4,3.6,2.4),(OX,0,.9),2.6,70,hexc('#eef1ff'),size_y=3.2)
area((3.6,-1.6,2.2),(OX,0,.8),1.3,40,hexc('#dfe6ff'),size_y=3.2)
area((-2.4,-3,4.2),(OX,0,.6),3,50,hexc('#e6e4fb'))

if mode=='poster':
    camera((.06,-8.0,1.42),(.06,0,1.42),lens=54,focus=(OX,-.15,1),fstop=.26)
    render(out,1200,1500,spp,scale,.1)
else:
    camera((0.0,-8.0,1.30),(0.0,0,1.17),lens=70,focus=(OX,-.15,1),fstop=.22)
    render(out,1416,896,spp,scale,.1)
