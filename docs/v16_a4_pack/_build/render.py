import numpy as np, math
from PIL import Image
from mesh import load, report

def hexrgb(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16) for i in (0,2,4)],dtype=np.float32)/255

class Cam:
    def __init__(self, right, up, W, H, s, center):
        r=np.array(right,float); u=np.array(up,float)
        self.R=r/np.linalg.norm(r); self.U=u/np.linalg.norm(u)
        self.F=np.cross(self.R,self.U)*-1   # forward = away from camera
        # right x up points toward the camera; forward is opposite
        self.W,self.H,self.s,self.C=W,H,s,np.array(center,float)
    def px(self,p):
        p=np.atleast_2d(np.asarray(p,float))-self.C
        return np.stack([self.W/2+self.s*(p@self.R), self.H/2-self.s*(p@self.U)],1)
    def depth(self,p): return (np.atleast_2d(p)-self.C)@self.F

def iso_cam(az, el, W,H,s,center):
    """camera placed at azimuth az (deg, from +x toward +y) and elevation el, z up"""
    a,e=math.radians(az),math.radians(el)
    toc=np.array([math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)])  # towards camera
    up0=np.array([0,0,1.0]); R=np.cross(up0,toc); R/=np.linalg.norm(R); U=np.cross(toc,R)
    return Cam(R,U,W,H,s,center)

def rotz(p,c,deg):
    a=math.radians(deg); ca,sa=math.cos(a),math.sin(a); q=p-np.array([c[0],c[1],0])
    return np.stack([q[...,0]*ca-q[...,1]*sa+c[0], q[...,0]*sa+q[...,1]*ca+c[1], q[...,2]],-1)
def rotxz(p,c,deg):  # CCW in x-z plane (z up), about point c=(x,z)
    a=math.radians(deg); ca,sa=math.cos(a),math.sin(a); x=p[...,0]-c[0]; z=p[...,2]-c[1]
    return np.stack([x*ca-z*sa+c[0], p[...,1], x*sa+z*ca+c[1]],-1)

def lathe_bottle(scale=1.0, n=64):
    pr=[[0,-122],[27,-122],[31,-119],[32.5,-112],[32.5,-50],[31,-45],[32.5,-40],[32.5,46],[28,62],[18,78],[14,84],[14,90],[15.5,90],[15.5,100],[0,100]]
    tris=[]
    for i in range(len(pr)-1):
        (r0,z0),(r1,z1)=pr[i],pr[i+1]
        for k in range(n):
            a0,a1=2*math.pi*k/n,2*math.pi*(k+1)/n
            p=lambda r,z,a:(r*math.cos(a)*scale,r*math.sin(a)*scale,z)
            A,B,C,D=p(r0,z0,a0),p(r0,z0,a1),p(r1,z1,a1),p(r1,z1,a0)
            tris+= [[A,B,C],[A,C,D]]
    return np.array(tris,float)

def pose(theta=0.0, phi=-30.0, parts=('base','servos','arm','follower','head','claws')):
    """assembled v16, design B (fixed base), crab claws. returns dict name->(tris, kind)"""
    M=report(); L=M['ARM_L']; G1H=M['G1H']; S2=M['S2']; PA=M['PA']; PB=M['PB']
    ho=np.array([L*math.cos(math.radians(theta))-G1H[0],0,L*math.sin(math.radians(theta))-G1H[1]])
    out={}
    out['base']=(load('base_fixed'),'frame')
    out['lift_servo']=(load('lift_servo'),'servo')
    out['arm']=(rotxz(load('arm'),(0,0),theta),'link')
    out['follower']=(rotxz(load('follower'),(S2[0],S2[1]),theta),'link')
    out['head']=(load('head')+ho,'frame')
    out['grip_servo']=(load('grip_servo')+ho,'servo')
    out['jaw_l']=(rotz(load('jaw_l_t'),PA,phi)+ho,'claw')
    out['jaw_r']=(rotz(load('jaw_r_t'),PB,-phi)+ho,'claw')
    out['_ho']=ho
    return out

STYLE={
 'color':dict(frame='#a9b3ae',link='#17909b',servo='#2a2e30',claw='#e8873a',bottle='#9fd3f0',ink='#101820',amb=0.52,dif=0.48,ground=True),
 'line':dict(frame='#f4f4f1',link='#eef6f6',servo='#d9dcdc',claw='#fbf3ea',bottle='#cfe6f2',ink='#0b1118',amb=0.80,dif=0.20,ground=False),
}

def raster(cam, items, ss=2):
    """items: list of (tris(N,3,3), rgb(3,), pid). returns depth, tid, pid arrays and per-tri normals/colors."""
    W,H=cam.W*ss,cam.H*ss
    depth=np.full((H,W),np.inf,np.float32); tid=np.full((H,W),-1,np.int32); pidb=np.full((H,W),-1,np.int16)
    NRM=[];COL=[];base=0
    for tris,rgb,pid in items:
        tris=np.asarray(tris,float)
        n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]); ln=np.linalg.norm(n,axis=1); ln[ln==0]=1; n/=ln[:,None]
        fa=n@cam.F  # facing: >0 means pointing away from camera
        keep=fa<0.0
        P=tris.reshape(-1,3)-cam.C
        X=(cam.W/2+cam.s*(P@cam.R))*ss; Y=(cam.H/2-cam.s*(P@cam.U))*ss; D=(P@cam.F)
        X=X.reshape(-1,3);Y=Y.reshape(-1,3);D=D.reshape(-1,3).astype(np.float64)
        NRM.append(n.astype(np.float32)); COL.append(np.tile(rgb,(len(tris),1)).astype(np.float32))
        for i in np.nonzero(keep)[0]:
            x=X[i];y=Y[i];d=D[i]
            x0=max(int(math.floor(x.min()-0.5)),0); x1=min(int(math.ceil(x.max()+0.5)),W-1)
            y0=max(int(math.floor(y.min()-0.5)),0); y1=min(int(math.ceil(y.max()+0.5)),H-1)
            if x1<x0 or y1<y0: continue
            det=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(det)<1e-9: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
            l0=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/det
            l1=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/det
            l2=1-l0-l1
            m=(l0>=-1e-6)&(l1>=-1e-6)&(l2>=-1e-6)
            if not m.any(): continue
            z=(l0*d[0]+l1*d[1]+l2*d[2]).astype(np.float32)
            sub=depth[y0:y1+1,x0:x1+1]; upd=m&(z<sub)
            if upd.any():
                sub[upd]=z[upd]; tid[y0:y1+1,x0:x1+1][upd]=base+i; pidb[y0:y1+1,x0:x1+1][upd]=pid
        base+=len(tris)
    return depth,tid,pidb,np.concatenate(NRM),np.concatenate(COL)

def dil(m,r):
    if r<=0: return m
    o=m.copy()
    for _ in range(r):
        t=o.copy(); t[1:]|=o[:-1]; t[:-1]|=o[1:]; t[:,1:]|=o[:,:-1]; t[:,:-1]|=o[:,1:]; o=t
    return o

def shade(cam, items, style='color', ss=2, bottle=None, bg=None, edge_w=1, sil_w=2, crease=38, zthr=3.0, shadow=False):
    st=STYLE[style]; ink=hexrgb(st['ink'])
    depth,tid,pidb,NRM,COL=raster(cam,items,ss)
    H,W=depth.shape; hit=tid>=0
    n=np.zeros((H,W,3),np.float32); n[hit]=NRM[tid[hit]]
    L1=np.array([0.35,-0.55,0.75]);L1/=np.linalg.norm(L1)
    L1=cam.R*L1[0]*-0.2+cam.U*0.75+(-cam.F)*0.6; L1/=np.linalg.norm(L1)   # camera-relative key light
    L2=cam.R*-0.8+cam.U*0.1+(-cam.F)*0.3; L2/=np.linalg.norm(L2)
    lam=np.clip(n@L1,0,1)*0.8+np.clip(n@L2,0,1)*0.25
    k=st['amb']+st['dif']*np.clip(lam,0,1.2)
    col=np.zeros((H,W,3),np.float32); col[hit]=COL[tid[hit]]
    img=col*k[...,None]
    # AO-ish: darken by depth gradient? skip. edges:
    e_sil=np.zeros((H,W),bool); e_cr=np.zeros((H,W),bool)
    # silhouette: hit vs not hit
    h=hit
    e_sil[:,1:]|=h[:,1:]!=h[:,:-1]; e_sil[1:,:]|=h[1:,:]!=h[:-1,:]
    # part changes & creases & depth jumps among hit-hit neighbours
    for ax in (0,1):
        a=(slice(None),slice(1,None)) if ax==1 else (slice(1,None),slice(None))
        b=(slice(None),slice(None,-1)) if ax==1 else (slice(None,-1),slice(None))
        both=h[a]&h[b]
        diff=both&(tid[a]!=tid[b])
        idx=np.nonzero(diff)
        if len(idx[0]):
            ta=tid[a][idx]; tb=tid[b][idx]
            dots=(NRM[ta]*NRM[tb]).sum(1)
            dz=np.abs(depth[a][idx]-depth[b][idx])
            pc=pidb[a][idx]!=pidb[b][idx]
            sel=(dots<math.cos(math.radians(crease)))|(dz>zthr)|pc
            tmp=np.zeros((H,W),bool); ii=(idx[0]+(1 if ax==0 else 0), idx[1]+(1 if ax==1 else 0))
            tmp[ii[0][sel],ii[1][sel]]=True
            e_cr|=tmp
    edges=dil(e_cr,edge_w-1)|dil(e_sil,sil_w-1)
    img[edges]=ink
    alpha=np.where(hit|dil(e_sil,sil_w-1),1.0,0.0).astype(np.float32)
    if bottle is not None:
        bd,bt,bp,bN,bC=raster(cam,[(bottle,hexrgb(st['bottle']),0)],ss)
        bh=bt>=0
        front=bh&(bd<depth)           # bottle in front of solid (or empty)
        # glass tint where bottle front-surface is in front of the solid
        tint=hexrgb(st['bottle']); a=0.26 if style=='color' else 0.35
        fh=front&hit; fo=front&~hit
        img=np.where(fh[...,None], img*(1-a)+tint*a, img)
        img=np.where(fo[...,None], tint*0.95, img)
        alpha=np.where(fo, a, alpha).astype(np.float32)
        # bottle silhouette line
        be=np.zeros((H,W),bool); be[:,1:]|=bh[:,1:]!=bh[:,:-1]; be[1:,:]|=bh[1:,:]!=bh[:-1,:]
        be=dil(be,1)&~(hit&(depth<np.where(bh,bd,np.inf)))
        lc=hexrgb('#3f86a8'); img=np.where(be[...,None], img*0.45+lc*0.55, img); alpha=np.where(be,np.maximum(alpha,0.9),alpha)
    # downsample
    def down(a): 
        if ss==1: return a
        s=a.reshape(H//ss,ss,W//ss,ss,*a.shape[2:]); return s.mean((1,3))
    al=down(alpha); rgb=down(img*alpha[...,None])/np.maximum(al[...,None],1e-6)
    out=np.concatenate([np.clip(rgb,0,1),al[...,None]],-1)
    return Image.fromarray((out*255+0.5).astype(np.uint8),'RGBA')

def items_from(poseD, style='color', skip=(), pidmap=None):
    st=STYLE[style]; it=[]; names=[]
    for k,v in poseD.items():
        if k.startswith('_') or k in skip: continue
        t,kind=v
        it.append((t,hexrgb(st[kind]),len(names))); names.append(k)
    return it,names
