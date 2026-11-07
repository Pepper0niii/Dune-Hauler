from build_pages2 import *
from renders import tip_gap, MOOD_PHI

def ho_of(th): return (100*math.cos(math.radians(th))+50, 100*math.sin(math.radians(th))-28)

# ------------------------------------------------------------------ 08 motion
def pg_motion():
    k=0.72; ext=(-52,238,-135,66); d=Dwg(k,ext,margin=(6,6,8,8))
    for tag,op in (('p45',0.30),('p0',0.30),('m45',0.30),('pick',1.0)): d.image(f'img/mot_{tag}.png',opacity=op)
    # car plate
    d.add(f'<rect x="-60" y="{f(51)}" width="68" height="3" fill="#8a949b" opacity=".85"/>'); d.text((-24,-58),'car plate · top z = −51',2.3,'#4a5a66',halo=False)
    # G1 arc and head-origin arc
    def arc(R0,c,a0,a1,color,dash):
        pts=[(c[0]+R0*math.cos(math.radians(a)),c[1]+R0*math.sin(math.radians(a))) for a in np.linspace(a0,a1,60)]
        d.path('M'+' L'.join(f'{f(x)},{f(-y)}' for x,y in pts),0.3,color,dash=dash)
    arc(100,(0,0),-45,45,DIM,'3 1.5')
    for th,lab,col in ((45,'+45°',INK),(0,'0°',INK),(-35,'−35°  pick',ACC),(-45,'−45°',INK)):
        a=math.radians(th); G=(100*math.cos(a),100*math.sin(a))
        d.line((0,0),G,0.2,col if th==-35 else '#7d8a92',dash='1.5 1.2')
        d.circle(G,d.mm(1.3),0.3,col,'#fff')
        r2=40; d.path('M'+' L'.join(f'{f(r2*math.cos(math.radians(t)))},{f(-r2*math.sin(math.radians(t)))}' for t in np.linspace(0,th,24)),0.25,col) if th else None
        rl=62 if th in (45,0) else 72
        pos=(rl*math.cos(a)+d.mm(1.5),rl*math.sin(a)+(d.mm(2.2) if th>=0 else -d.mm(0.5)))
        d.text(pos,lab,2.5,col,weight=700,anchor='start')
    d.pivot((0,0),'S1',-4,4.5)
    # reach at the pick
    hx,hz=ho_of(-35); gx=hx+51.38; gz=hz-1.5
    d.dim_u(0,gx,-122,f'{gx:.1f}  reach to the bottle centre at the pick',f1=-60,f2=-96,tpos=-1.6,color=ACC)
    d.line((gx,-40),(gx,-125),0.2,'#2a7da0',dash='3 1 1 1')
    d.circle((gx,gz),d.mm(1.2),0.3,'#2a7da0','#fff')
    svg=d.svg(); vbw=d.vb()[2]
    rows=''
    for th in (45,20,0,-20,-35,-45):
        hx,hz=ho_of(th); rows+=f'<tr{" style=\"background:#fdeede;font-weight:700\"" if th==-35 else ""}><td class="n">{th:+d}°{" · pick" if th==-35 else ""}</td><td class="n">{hx+51.38:.1f}</td><td class="n">{hz-1.5:.1f}</td></tr>'
    # mini parallelogram
    q=Dwg(0.30,(-22,150,-62,66),margin=(4,10,4,4))
    for th,col,op in ((0,'#9aa7af',1),(30,'#17909b',1)):
        a=math.radians(th); c,s_=math.cos(a),math.sin(a)
        S1=(0,0);S2=(0,-40);G1=(100*c,100*s_);G2=(100*c,100*s_-40)
        q.line(S1,G1,1.3,col,op=op);q.line(S2,G2,1.3,col,op=op);q.line(G1,G2,1.3,col,op=op);q.line(S1,S2,1.3,col,op=op)
        for p in (S1,S2,G1,G2): q.circle(p,q.mm(1.1),0.3,INK,'#fff')
        if th==30: q.text((G1[0]+9,G1[1]+4),'G1',2.5,weight=700); q.text((G2[0]+9,G2[1]-3),'G2',2.5,weight=700)
        else: q.text((G1[0]+9,G1[1]+4),'G1',2.5,'#6a7a86',weight=700,halo=False); q.text((G2[0]+9,G2[1]-3),'G2',2.5,'#6a7a86',weight=700,halo=False)
    q.text((-9,5),'S1',2.5,weight=700); q.text((-9,-45),'S2',2.5,weight=700)
    q.path('M40,0 '+' L'.join(f'{f(40*math.cos(math.radians(t)))},{f(-40*math.sin(math.radians(t)))}' for t in np.linspace(0,30,16)),0.25,TEAL)
    q.text((56,-10),'θ',2.8,TEAL,weight=800,halo=False)
    svgq=q.svg()
    body=f'''<div class="abs" style="left:11mm;top:24mm">{svg}</div>
<div class="abs" style="left:226mm;right:11mm;top:27mm"><div class="h2">Gripping point</div><div class="note mono" style="font-size:2.2mm;margin-bottom:1.5mm">Ø59 bottle centre, mm from S1</div>
<table><tr><th class="n">arm θ</th><th class="n">x</th><th class="n">z</th></tr>{rows}</table>
<div class="note" style="margin-top:4mm"><b>Arm travel −45° … +45°.</b> The pick pose (−35°) puts the claws <b>35.9 mm below the car plate</b> and 183.3 mm out from the shoulder. The reach is greatest with the arm level, 201.4 mm.</div>
<div class="h2" style="margin-top:5mm">Parallelogram</div>{svgq}
<div class="note" style="margin-top:1mm">Level at every θ: the follower always stays parallel to the arm.</div>
<div class="note" style="margin-top:3mm">Lift torque with a 500 ml bottle: <b>{R['lift_torque_kgcm_500ml']} kg·cm</b>.</div></div>'''
    return frame(8,'l','Motion envelope','Where the clamp can reach',body,'1 : 1.4')

# ------------------------------------------------------------------ 09 moods
def face(mood,col,size=24):
    ink='#14212b'; tint={'curious':'#d7eef7','reaching':'#fbecc9','careful':'#e3dffa','gotcha':'#fbd9d0','proud':'#d3efe0','relieved':'#f8dce5'}[mood]
    def eye(cx,cy,r=9): return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="{ink}" stroke-width="2"/>'
    def pup(cx,cy,dx=0,dy=0,r=4.4): return f'<circle cx="{cx+dx}" cy="{cy+dy}" r="{r}" fill="{ink}"/>'
    sw=f'stroke="{ink}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    star=lambda cx,cy,r: f'<path d="M{cx} {cy-r} L{cx+r*.3} {cy-r*.3} L{cx+r} {cy} L{cx+r*.3} {cy+r*.3} L{cx} {cy+r} L{cx-r*.3} {cy+r*.3} L{cx-r} {cy} L{cx-r*.3} {cy-r*.3}Z" fill="#fff"/>'
    s=''
    if mood=='curious':
        s=eye(33,46,11)+eye(67,46,11)+pup(33,46,3,-2,5)+pup(67,46,3,-2,5)+f'<path d="M20 24 Q33 14 46 22" {sw}/><path d="M54 22 Q67 14 80 24" {sw}/><ellipse cx="50" cy="73" rx="5.5" ry="7" fill="{ink}"/>'
    elif mood=='reaching':
        s=eye(33,46,9)+eye(67,46,9)+pup(33,46,3,4)+pup(67,46,3,4)+f'<path d="M20 32 L44 24" {sw}/><path d="M56 24 L80 32" {sw}/><path d="M40 70 Q50 78 60 70" {sw}/>'
    elif mood=='careful':
        s=eye(33,46,9)+eye(67,46,9)+pup(33,48,0,2,4)+pup(67,48,0,2,4)+f'<path d="M21 46 H45 M55 46 H79" stroke="{ink}" stroke-width="2.4"/><rect x="22" y="36" width="22" height="9.5" fill="{tint}"/><rect x="56" y="36" width="22" height="9.5" fill="{tint}"/><path d="M21 46 H45 M55 46 H79" stroke="{ink}" stroke-width="3" stroke-linecap="round"/><path d="M22 31 L44 34" {sw}/><path d="M56 34 L78 31" {sw}/><path d="M42 72 H58" {sw}/>'
    elif mood=='gotcha':
        s=f'<path d="M22 50 Q33 36 44 50" {sw}/><path d="M56 50 Q67 36 78 50" {sw}/><path d="M32 64 Q50 90 68 64 Z" fill="#fff" stroke="{ink}" stroke-width="3" stroke-linejoin="round"/><circle cx="22" cy="64" r="5" fill="#f08a73" opacity=".7"/><circle cx="78" cy="64" r="5" fill="#f08a73" opacity=".7"/>'
    elif mood=='proud':
        s=eye(33,44,11)+eye(67,44,11)+star(33,44,7)+star(67,44,7)+f'<path d="M22 24 Q33 16 44 22" {sw}/><path d="M56 22 Q67 16 78 24" {sw}/><path d="M30 64 Q50 84 70 64" {sw}/><path d="M86 14 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2z" fill="{col}"/><path d="M10 20 l1.5 4 4 1.5 -4 1.5 -1.5 4 -1.5 -4 -4 -1.5 4 -1.5z" fill="{col}"/>'
    elif mood=='relieved':
        s=f'<path d="M22 46 Q33 56 44 46" {sw}/><path d="M56 46 Q67 56 78 46" {sw}/><path d="M22 30 Q31 24 42 30" {sw}/><path d="M58 30 Q69 24 78 30" {sw}/><path d="M42 70 Q46 75 50 70 Q54 75 58 70" {sw}/><path d="M84 22 q-5 8 0 11 q5 -3 0 -11z" fill="#8fd0ee" stroke="{ink}" stroke-width="1.6"/>'
    return f'<svg viewBox="0 0 100 100" width="{size}mm" height="{size}mm"><circle cx="50" cy="52" r="45" fill="{tint}" stroke="{ink}" stroke-width="2.6"/>{s}</svg>'

def arm_mini(theta,col):
    q=Dwg(0.088,(-14,236,-114,62),margin=(1,1,1,1))
    a=math.radians(theta); c,s=math.cos(a),math.sin(a)
    q.add('<rect x="-30" y="51" width="50" height="4" fill="#8a949b"/>')
    S1=(0,0);S2=(0,-40);G1=(100*c,100*s);G2=(100*c,100*s-40)
    q.line(S1,G1,1.5,'#17909b'); q.line(S2,G2,1.5,'#17909b'); q.line(G1,G2,1.8,'#7d8a92'); q.line(S1,S2,1.8,'#7d8a92')
    def rect(x0,x1,z0,z1,fill,stroke=INK):
        q.add(f'<rect x="{f(x0)}" y="{f(-z1)}" width="{f(x1-x0)}" height="{f(z1-z0)}" fill="{fill}" stroke="{stroke}" stroke-width="{f(q.mm(0.15))}" rx="2"/>')
    rect(G1[0]-7,G1[0]+57,G1[1]-47,G1[1]+28,'#cfd5d3')                 # head
    rect(G1[0]+20,G1[0]+60,G1[1]-20,G1[1]+31.6,'#2a2e30')              # grip servo
    rect(G1[0]+37.6,G1[0]+124.7,G1[1]-40,G1[1]-20,'#e8873a')           # claws
    q.line(S1,G1,1.5,'#17909b'); q.line(S2,G2,1.5,'#17909b')
    for p in (S1,S2,G1,G2): q.circle(p,q.mm(0.8),0.2,INK,'#fff')
    q.text((-6,56),f'arm {theta:+d}°',2.3,col,weight=800,halo=False,anchor='start')
    return q.svg()

MOODS=[
 ('curious','Curious',10,'Wide awake','Arm up at +10°, claws open to −30°: 93.5 mm between the tips. Nothing gripped yet; looking for something to hold.'),
 ('reaching','Reaching',-12,'Hopeful','The arm swings down toward the pick pose at −35°. The head stays level the whole way, so the claws arrive flat.'),
 ('careful','Careful',-35,'Closing in','At the bottle, the claws close in from 93 to 44.5 mm. The two V’s find the bottle and centre it themselves.'),
 ('gotcha','Got it!',-35,'Held','Ø59 bottle on four lines of contact, claws at −11.2°, tips 44.5 mm. Rigid teeth, a squeeze of 0.3 mm.'),
 ('proud','Proud',10,'Carrying','Lifted to +10° with the bottle in the V’s. The lift servo is carrying about 14.9 kg·cm (500 ml).'),
 ('relieved','Relieved',-35,'Letting go','Bottle set down, claws ease open back toward −30°. Arm free to lift away: and then curious again.'),
]
def pg_moods():
    ts=[(0,10,93.5),(1.8,10,93.5),(3.4,-35,93.5),(4.8,-35,42.5),(6.8,10,42.5),(8.6,10,42.5),(10.2,-35,42.5),(11.2,-35,93.5),(12.8,10,93.5),(14.6,-35,93.5)]
    ease=lambda x: 2*x*x if x<.5 else 1-(-2*x+2)**2/2
    bands=[(0,1.8,'curious'),(1.8,3.4,'reaching'),(3.4,4.8,'careful'),(4.8,6.8,'gotcha'),(6.8,8.6,'proud'),(8.6,10.2,'careful'),(10.2,11.2,'relieved'),(11.2,12.8,'curious'),(12.8,14.6,'reaching')]
    X0,X1,Y0,Y1,T=16,174,9,36,14.6   # plot box in mm (k=1)
    q=Dwg(1.0,(0,188,0,45),margin=(0,0,0,0))
    tx=lambda t: X0+(X1-X0)*t/T
    for a,b,m in bands:
        q.add(f'<rect x="{f(tx(a))}" y="{-Y1+0}" width="{f(tx(b)-tx(a))}" height="{Y1-Y0}" fill="{PAL[m]}" opacity=".16"/>')
        q.add(f'<line x1="{f(tx(a))}" y1="{-Y1}" x2="{f(tx(a))}" y2="{-Y0}" stroke="#fff" stroke-width=".4"/>')
    # curves
    def curve(idx,y_of,col,w):
        pts=[]
        for i in range(len(ts)-1):
            t0,t1=ts[i][0],ts[i+1][0]; v0,v1=ts[i][idx],ts[i+1][idx]
            for j in range(0,21):
                u=j/20; pts.append((tx(t0+(t1-t0)*u), y_of(v0+(v1-v0)*ease(u))))
        q.path('M'+' L'.join(f'{f(x)},{f(-y)}' for x,y in pts),w,col)
    gy=lambda g: Y0+(Y1-Y0)*(g/100.0); ay=lambda th: Y0+(Y1-Y0)*((th+45)/90.0)
    for gv in (0,25,50,75,100): q.line((X0,gy(gv)),(X1,gy(gv)),0.12,'#cfd6da'); q.text((X0-1.5,gy(gv)),str(gv),2.2,ACC,anchor='end',halo=False)
    for th in (-35,0,45): q.text((X1+1.6,ay(th)),f'{th:+d}°' if th else '0°',2.2,TEAL,anchor='start',halo=False)
    curve(2,gy,ACC,0.7); curve(1,ay,TEAL,0.7)
    for t in (0,2,4,6,8,10,12,14): q.line((tx(t),Y0),(tx(t),Y0-1.2),0.2,INK); q.text((tx(t),Y0-3.6),f'{t}',2.2,'#6a7a86',halo=False)
    q.text((X0-1.5,Y1+3.6),'tip gap mm',2.3,ACC,anchor='end',weight=700,halo=False); q.text((X1+1.5,Y1+3.6),'arm θ',2.3,TEAL,anchor='start',weight=700,halo=False)
    q.text(((X0+X1)/2,Y0-7.2),'seconds · one pick-and-place cycle, design B (no swivel)',2.3,'#6a7a86',halo=False)
    svgc=q.svg()
    # face row above chart (HTML, positioned over the plot)
    NM={'curious':'Curious','reaching':'Reaching','careful':'Careful','gotcha':'Got it!','proud':'Proud','relieved':'Relieved'}
    faces=''.join(f'<div style="position:absolute;left:{tx((a+b)/2)-8:.1f}mm;top:0;width:16mm;text-align:center">{face(m,PAL[m],size=8)}<div style="font-size:2mm;font-weight:700;color:{PAL[m]};margin-top:-.2mm;letter-spacing:.02em">{NM[m]}</div></div>' for a,b,m in bands)
    cards=''
    for i,(m,name,th,tag,txt) in enumerate(MOODS):
        phi=MOOD_PHI[m]; g=tip_gap(phi); col=PAL[m]
        pq=Dwg(0.27,(-72,72,-18,100),margin=(0,0,0,0)); pq.image(f'img/mood_{m}.png')
        # bottle circle in mood-cam frame: u=-y, v=x
        if m in ('gotcha','proud'): pq.circle((0,51.38),29.5,0.3,'#2a7da0','#9fd3f0',fop=0.4)
        if m in ('careful',): pq.circle((0,51.38),29.5,0.3,'#2a7da0','none',dash='2 1.2')
        if m in ('relieved',): pq.circle((0,51.38),29.5,0.3,'#2a7da0','#9fd3f0',fop=0.25)
        if m in ('curious','reaching'): pq.circle((0,60),0.01,0.1,'none','none')
        cards+=f'''<div style="border:.35mm solid {col};border-radius:2.2mm;overflow:hidden;position:relative;height:56mm;background:#fff">
<div style="background:{col};color:#fff;padding:.9mm 2.4mm;display:flex;justify-content:space-between;align-items:baseline"><span style="font-weight:800;font-size:3.5mm;letter-spacing:.02em">{name}</span><span style="font-size:2.4mm;font-weight:600;letter-spacing:.08em;text-transform:uppercase;opacity:.95">{tag}</span></div>
<div style="display:flex;gap:1mm;padding:1.6mm 2mm 0 2mm;align-items:center">
 <div style="flex:none;width:21mm">{face(m,col,20)}</div><div style="flex:none">{pq.svg()}</div><div style="flex:none;width:22mm;margin-left:.5mm">{arm_mini(th,col)}</div></div>
<div style="position:absolute;left:2.4mm;right:2.4mm;bottom:1.4mm"><div class="mono" style="font-size:2.15mm;color:{col};font-weight:700;margin-bottom:.5mm">claw {phi:+.1f}° · tips {g:.1f} mm · arm {th:+d}°</div><div class="note" style="font-size:2.3mm;line-height:1.35">{txt}</div></div></div>'''
    body=f'''<div class="abs" style="left:11mm;right:11mm;top:23mm"><div style="font-size:7.4mm;font-weight:800;letter-spacing:-.01em;line-height:1.05">How the clamp <span style="color:#e8573a">feels</span></div>
<div class="note" style="font-size:2.8mm;margin-top:1.2mm;max-width:172mm">A robot arm has no face, but its motion has a mood. This is one real pick-and-place cycle, drawn as the curves the servos follow, and the six moods you can read into it. The faces are the feeling; every number is a measurement.</div></div>
<div class="abs" style="left:11mm;top:43mm;width:188mm;height:12mm">{faces}</div>
<div class="abs" style="left:11mm;top:54mm">{svgc}</div>
<div class="abs" style="left:11mm;right:11mm;top:101mm;display:grid;grid-template-columns:1fr 1fr;gap:3.2mm 3.5mm">{cards}</div>'''
    return frame(9,'p','How the clamp feels','Six moods in one pick-and-place cycle',body,'curves: claw tip gap and arm angle vs. time')
