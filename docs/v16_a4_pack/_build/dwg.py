import math
INK='#14212b'; DIM='#0b5f74'; ACC='#e8873a'; TEAL='#17909b'
def f(x): return f'{x:.3f}'.rstrip('0').rstrip('.')
class Dwg:
    """SVG drawing in world mm. u = right, v = up (v is flipped into SVG y). k = paper mm per world mm."""
    def __init__(self, k, ext, margin=(10,10,10,10), href=None):
        self.k=k; self.u0,self.u1,self.v0,self.v1=ext; self.m=margin; self.o=[]; self.href=href
    def mm(self,x): return x/self.k              # paper mm -> world units
    def vb(self):
        l,r,b,t=self.m
        return (self.u0-l, -(self.v1+t), (self.u1-self.u0)+l+r, (self.v1-self.v0)+b+t)
    def add(self,s): self.o.append(s)
    def image(self,href,ext=None,opacity=1):
        u0,u1,v0,v1=ext or (self.u0,self.u1,self.v0,self.v1)
        self.add(f'<image href="{href}" x="{f(u0)}" y="{f(-v1)}" width="{f(u1-u0)}" height="{f(v1-v0)}" preserveAspectRatio="none" opacity="{opacity}"/>')
    def line(self,p,q,w=0.25,color=INK,dash=None,op=1):
        d=f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<line x1="{f(p[0])}" y1="{f(-p[1])}" x2="{f(q[0])}" y2="{f(-q[1])}" stroke="{color}" stroke-width="{f(self.mm(w))}"{d} stroke-opacity="{op}" stroke-linecap="round"/>')
    def circle(self,c,r,w=0.25,color=INK,fill='none',dash=None,op=1,fop=1):
        d=f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<circle cx="{f(c[0])}" cy="{f(-c[1])}" r="{f(r)}" stroke="{color}" stroke-width="{f(self.mm(w))}" fill="{fill}" fill-opacity="{fop}" stroke-opacity="{op}"{d}/>')
    def path(self,d,w=0.25,color=INK,fill='none',dash=None,op=1):
        dd=f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<path d="{d}" stroke="{color}" stroke-width="{f(self.mm(w))}" fill="{fill}"{dd} stroke-opacity="{op}" stroke-linecap="round" stroke-linejoin="round"/>')
    def text(self,p,s,size=2.6,color=INK,anchor='middle',weight=500,halo=True,rot=0,family=None,dy=0.35):
        fs=self.mm(size); x,y=p[0],-p[1]
        tr=f' transform="rotate({rot} {f(x)} {f(y)})"' if rot else ''
        halo_s=f' paint-order="stroke" stroke="#fff" stroke-width="{f(self.mm(0.9))}" stroke-linejoin="round"' if halo else ''
        fam=f' font-family="{family}"' if family else ''
        self.add(f'<text x="{f(x)}" y="{f(y+fs*dy)}" font-size="{f(fs)}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}"{fam}{halo_s}{tr}>{s}</text>')
    def arrow(self,tip,frm,L=2.0,W=0.5,color=DIM):
        dx,dy=frm[0]-tip[0],frm[1]-tip[1]; n=math.hypot(dx,dy) or 1; dx/=n; dy/=n
        L=self.mm(L); W=self.mm(W)
        a=(tip[0]+dx*L-dy*W, tip[1]+dy*L+dx*W); b=(tip[0]+dx*L+dy*W, tip[1]+dy*L-dx*W)
        self.add(f'<polygon points="{f(tip[0])},{f(-tip[1])} {f(a[0])},{f(-a[1])} {f(b[0])},{f(-b[1])}" fill="{color}"/>')
    def dim_u(self,u1,u2,vline,text,f1=None,f2=None,color=DIM,size=2.7,off=0.0,tpos=1,unit=''):
        """horizontal dimension between u1,u2 drawn at v=vline; f1,f2 = feature v levels for the extension lines"""
        g=self.mm(1.2); e=self.mm(1.5)
        for u,fv in ((u1,f1),(u2,f2)):
            if fv is not None:
                s=1 if vline>fv else -1
                self.line((u,fv+s*g),(u,vline+s*e),0.18,color)
        self.line((u1,vline),(u2,vline),0.25,color)
        self.arrow((u1,vline),(u2,vline),color=color); self.arrow((u2,vline),(u1,vline),color=color)
        self.text(((u1+u2)/2+off,vline+tpos*self.mm(2.0)),text,size,color)
    def dim_v(self,v1,v2,uline,text,f1=None,f2=None,color=DIM,size=2.7,tside=1,off=0.0):
        g=self.mm(1.2); e=self.mm(1.5)
        for v,fu in ((v1,f1),(v2,f2)):
            if fu is not None:
                s=1 if uline>fu else -1
                self.line((fu+s*g,v),(uline+s*e,v),0.18,color)
        self.line((uline,v1),(uline,v2),0.25,color)
        self.arrow((uline,v1),(uline,v2),color=color); self.arrow((uline,v2),(uline,v1),color=color)
        self.text((uline+tside*self.mm(2.2),(v1+v2)/2+off),text,size,color,anchor='middle',rot=-90)
    def cross(self,c,r=2.5,w=0.2,color=INK):
        r=self.mm(r); self.line((c[0]-r,c[1]),(c[0]+r,c[1]),w,color); self.line((c[0],c[1]-r),(c[0],c[1]+r),w,color)
    def pivot(self,c,label,dx=3.0,dy=3.0,size=2.6,color=INK):
        self.circle(c,self.mm(1.6),0.3,color,'#fff'); self.cross(c,2.8,0.18,color)
        self.text((c[0]+self.mm(dx),c[1]+self.mm(dy)),label,size,color,weight=700)
    def badge(self,c,n,r=2.6,fill=INK,color='#fff',size=3.2):
        self.circle(c,self.mm(r),0.3,'#fff',fill)
        self.text(c,str(n),size,color,weight=700,halo=False,dy=0.36)
    def leader(self,frm,to,w=0.22,color=INK,dot=True):
        self.line(frm,to,w,color)
        if dot: self.circle(to,self.mm(0.55),0.1,color,color)
    def svg(self,extra=''):
        x,y,w,h=self.vb()
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{f(x)} {f(y)} {f(w)} {f(h)}" width="{f(w*self.k)}mm" height="{f(h*self.k)}mm" '
                f'style="display:block;overflow:visible" {extra}>'+''.join(self.o)+'</svg>')
