import sys, os
from post import finish
from concurrent.futures import ProcessPoolExecutor
O='../out/'
def job(a):
    n,kw=a
    if os.path.exists(O+n+'.png'): finish(O+n+'.png',O+n+'_f.jpg',**kw)
V=(.62,.58,.86)
S={
 '1':dict(lo=.10,hi=.90,gamma=.94,s=1.5,scurve=.28,tint_hi=(.016,.004,-.004),halo=.30,halo_th=.72,grain=.024,soft=.10),
 '2':dict(lo=.08,hi=.90,gamma=.95,s=1.45,scurve=.28,tint_sh=(-.004,0,.014),tint_hi=(.016,.006,-.006),halo=.24,halo_th=.75,grain=.026,soft=.08),
 '3':dict(lo=.10,hi=.90,gamma=.94,s=1.38,scurve=.22,tint_sh=(.0,-.002,.016),halo=.34,halo_th=.68,grain=.028,soft=.16),
 '4':dict(lo=.0,hi=.94,gamma=.95,s=1.08,scurve=.10,tint_sh=(.050,.046,.058),halo=.28,halo_th=.55,halo_col=(1,.62,.55),grain=.034,soft=.14),
}
jobs=[]
for k,kw in S.items():
    p=dict(kw); c=dict(kw)
    if k in '123': c['washes']=[(.0,1.0,.42,.50,V,.30,'mix')]
    jobs+= [(f's{k}p',p),(f's{k}c',c)]
if __name__=='__main__':
    want=sys.argv[1:]
    jobs=[j for j in jobs if not want or j[0] in want]
    with ProcessPoolExecutor(3) as ex: list(ex.map(job,jobs))
