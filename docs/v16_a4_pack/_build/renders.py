import sys, os, json, time
from render import *
M=report()
IMG='img'
def save(im,name,bgc=None):
    im.save(f'{IMG}/{name}.png',optimize=True)

def fit_iso(P,az,el,s,pad=18,extra=None):
    pts=np.concatenate([v[0].reshape(-1,3) for k,v in P.items() if not k.startswith('_')]+([extra] if extra is not None else []))
    c0=iso_cam(az,el,10,10,s,(0,0,0))
    uv=np.stack([pts@c0.R,pts@c0.U],1); lo,hi=uv.min(0)-pad,uv.max(0)+pad
    W=int(math.ceil((hi[0]-lo[0])*s)); H=int(math.ceil((hi[1]-lo[1])*s))
    cu,cv=(lo+hi)/2
    center=c0.R*cu+c0.U*cv
    return iso_cam(az,el,W,H,s,center)

def ortho(R,U,x0,x1,y0,y1,s):
    """(u,v) extents in world mm -> camera"""
    W=int(round((x1-x0)*s)); H=int(round((y1-y0)*s))
    c=Cam(R,U,W,H,s,(0,0,0))
    cu,cv=(x0+x1)/2,(y0+y1)/2
    c.C=c.R*cu+c.U*cv
    return c

def bottle_at(P,D,cx):
    ho=P['_ho']; return lathe_bottle(D/65)+np.array([ho[0]+cx,0,ho[2]-1.5])

def tip_gap(phi):
    a=math.radians(phi); P=M['PA']; T=M['TIP_T']
    return -2*(P[1]+(T[0]-P[0])*math.sin(a)+(T[1]-P[1])*math.cos(a))
def phi_for_gap(g):
    lo,hi=M['PHI_T']
    for _ in range(50):
        m=(lo+hi)/2
        if tip_gap(m)>g: lo=m
        else: hi=m
    return (lo+hi)/2
MOOD_PHI={'curious':-30.0,'reaching':-30.0,'careful':phi_for_gap(62.0),'gotcha':-11.2,'proud':-11.2,'relieved':phi_for_gap(76.0)}
JOBS={}
def job(f): JOBS[f.__name__]=f; return f

@job
def hero():
    P=pose(-35,-11.2); bt=bottle_at(P,59,51.38)
    cam=fit_iso(P,-38,20,7.2,pad=10)
    cam.H=int(cam.H*1.0)
    it,_=items_from(P,'color'); im=shade(cam,it,'color',ss=2,bottle=bt)
    save(im,'hero'); json.dump(dict(W=cam.W,H=cam.H),open(f'{IMG}/hero.json','w'))

@job
def overview():
    P=pose(-8,-30); cam=fit_iso(P,-40,22,8.6,pad=8)
    it,_=items_from(P,'color'); im=shade(cam,it,'color',ss=2)
    save(im,'overview')
    pk=lambda p: [float(x) for x in cam.px(p)[0]]
    json.dump(dict(W=cam.W,H=cam.H),open(f'{IMG}/overview.json','w'))
    # save camera for callouts
    np.save(f'{IMG}/overview_cam.npy',np.array([*cam.R,*cam.U,*cam.C,cam.W,cam.H,cam.s]))

EXPL={'base':(-18,0,-62),'lift_servo':(-6,0,-22),'arm':(20,0,46),'follower':(34,0,-30),
      'head':(66,0,-4),'grip_servo':(66,0,62),'jaw_l':(66,-30,-58),'jaw_r':(66,30,-58)}
@job
def exploded():
    P=pose(0,-20)
    Q={}
    for k,v in P.items():
        if k.startswith('_'): continue
        t,kind=v; Q[k]=(t+np.array(EXPL[k]),kind)
    cam=fit_iso(Q,-42,24,7.4,pad=10)
    it,names=items_from(Q,'color'); im=shade(cam,it,'color',ss=2)
    save(im,'exploded')
    np.save(f'{IMG}/exploded_cam.npy',np.array([*cam.R,*cam.U,*cam.C,cam.W,cam.H,cam.s]))

S2D=6.3   # px/mm for 2D drawing views (page scale 0.8 -> ~200 dpi)
VIEWS={
 'side': dict(R=(1,0,0),U=(0,0,1),ext=(-52,238,-62,42),th=0,ph=-30),
 'plan': dict(R=(1,0,0),U=(0,1,0),ext=(-52,238,-72,72),th=0,ph=-30),
 'front':dict(R=(0,1,0),U=(0,0,1),ext=(-72,72,-62,42),th=0,ph=5.34),
}
@job
def ortho_views():
    for n,v in VIEWS.items():
        P=pose(v['th'],v['ph']); cam=ortho(v['R'],v['U'],*v['ext'],S2D)
        it,_=items_from(P,'line'); im=shade(cam,it,'line',ss=2,edge_w=1,sil_w=2)
        save(im,n)

@job
def claw_plans():
    """local frame (head origin at 0): claws only, top view, line style"""
    for tag,ph in [('open',-30),('d48',-2.32),('d59',-11.2),('closed',5.34),('cube',1.8)]:
        P=pose(0,ph); ho=P['_ho']
        Q={k:(P[k][0]-ho,'claw') for k in ('jaw_l','jaw_r')}
        cam=ortho((1,0,0),(0,1,0),-30,100,-72,72,9.0)
        it,_=items_from(Q,'line'); im=shade(cam,it,'line',ss=2,edge_w=1,sil_w=2,crease=30)
        save(im,f'claw_{tag}')

@job
def motion():
    cam=ortho((1,0,0),(0,0,1),-52,238,-135,66,S2D)
    for th,ph,tag in [(45,-30,'p45'),(0,-30,'p0'),(-45,-30,'m45'),(-35,-11.2,'pick'),(20,-30,'p20'),(-20,-30,'m20')]:
        P=pose(th,ph); it,_=items_from(P,'color')
        bt=bottle_at(P,59,51.38) if tag=='pick' else None
        im=shade(cam,it,'color',ss=2,bottle=bt); save(im,f'mot_{tag}')

@job
def moods():
    # plan, tips up, claws only, colour. states: open, reaching(open), careful d48 approach, gripped d59, carry (d59), release
    states=MOOD_PHI
    for k,ph in states.items():
        P=pose(0,ph); ho=P['_ho']
        Q={n:(P[n][0]-ho,'claw') for n in ('jaw_l','jaw_r')}
        cam=ortho((0,-1,0),(1,0,0),-72,72,-18,100,8.0)
        it,_=items_from(Q,'color'); im=shade(cam,it,'color',ss=2,crease=30)
        save(im,f'mood_{k}')

@job
def template():
    P=pose(0,-30); Q={'base':P['base']}
    cam=ortho((1,0,0),(0,1,0),-50,14,-30,30,11.811)   # exactly 300 dpi at 1:1
    it,_=items_from(Q,'line'); im=shade(cam,it,'line',ss=2,edge_w=1,sil_w=2,crease=30)
    save(im,'template')

if __name__=='__main__':
    names=sys.argv[1:] or list(JOBS)
    for n in names:
        t=time.time(); JOBS[n](); print(n,round(time.time()-t,1),flush=True)
