from build_pages1 import *

def centre_x(svgw,k,vbw): return (297-vbw*k)/2

# ------------------------------------------------------------------ 04 side elevation
def pg_side():
    k=0.84; d=Dwg(k,(-52,238,-62,42),margin=(14,20,16,18)); d.image('img/side.png')
    d.line((-50,0),(236,0),0.15,'#9aa7af',dash='4 1.5 1 1.5')
    for p,l,dx,dy in (((0,0),'S1',-4.5,4.5),((0,-40),'S2',-4.5,-4.5),((100,0),'G1',4.5,4.5),((100,-40),'G2',4.5,-4.5)): d.pivot(p,l,dx,dy)
    d.dim_u(0,100,36,'100  arm  S1 → G1',f1=12,f2=14)
    d.dim_u(0,100,-56,'100  follower  S2 → G2',f1=-46.5,f2=-46.5,tpos=-1.6)
    d.dim_u(-42,224.7,-63,'266.7 overall, claws open  (273.7 closed)',f1=-51,f2=-40,tpos=-1.6)
    d.dim_u(-42,7,22,'49',f1=15.8,f2=15.8)
    d.dim_v(0,-40,16,'40',f1=0,f2=-40); d.dim_v(0,-40,84,'40',f1=0,f2=-40)
    d.dim_v(-51,15.8,-47,'66.8',f1=-42,f2=-42,tside=-1)
    d.dim_v(-40,31.6,243,'71.6  grip servo top to claw underside',f1=157,f2=224)
    d.dim_v(-40,-20,231,'20',f1=224,f2=224,size=2.5)
    for n,pt,lab in ((1,(-38,-46),(-47,-30)),(2,(-24,9),(-30,27)),(3,(60,-2),(60,18)),(4,(70,-40.4),(70,-25)),(5,(110,-6),(122,6)),(6,(140,31),(148,40)),(7,(200,-22),(206,-5))):
        d.leader(lab,pt); d.badge(lab,n)
    svg=d.svg(); vbw=d.vb()[2]
    key='<div class="abs" style="left:11mm;right:11mm;top:166mm;display:grid;grid-template-columns:1.05fr 1fr .95fr 1.1fr;gap:7mm">'+\
    '<div><div class="h2">Linkage</div><div class="note">Arm and follower are <b>equal 100 mm links on 40 mm centres</b> (S1–S2 = G1–G2 = 40): a parallelogram. The head, and the claws on it, stay level as the arm swings.</div></div>'+\
    '<div><div class="h2">Pose shown</div><div class="note">Arm horizontal (θ = 0°), claws open at −30°. Arm travel in v16 is ±45°; the pick pose is −35°. View from −y, so the near claw is the left one (7); the right claw (8) is hidden directly behind it.</div></div>'+\
    '<div><div class="h2">Heights</div><div class="note">S1 sits <b>51 mm</b> above the car plate. Base 66.8 mm tall. The claws are a 20 mm slab, from 12 mm below to 8 mm above the head origin.</div></div>'+\
    '<div><div class="h2">Parts</div><div class="note" style="font-size:2.3mm;line-height:1.7;columns:2;column-gap:3mm">'+''.join(f'<div style="white-space:nowrap"><span class="bd" style="width:3.8mm;height:3.8mm;line-height:3.8mm;font-size:2.2mm;margin-right:1.2mm">{n}</span>{PARTS[n]}</div>' for n in PARTS)+'</div></div></div>'
    return frame(4,'l','Side elevation','Dimensions · seen from the −y side',f'<div class="abs" style="left:{f(centre_x(0,k,vbw))}mm;top:27mm">{svg}</div>'+key,'1 : 1.2')

# ------------------------------------------------------------------ 05 plan
def pg_plan():
    k=0.8; d=Dwg(k,(-52,238,-72,72),margin=(18,18,14,10)); d.image('img/plan.png')
    d.line((-50,0),(236,0),0.15,'#9aa7af',dash='4 1.5 1 1.5')
    d.dim_u(-42,224.7,-76,'266.7  overall length, claws open',f1=-23,f2=-62.1,tpos=-1.6)
    d.dim_v(-62.1,62.1,239,'124.2  claws open',f1=190,f2=190)
    d.dim_v(-30.8,30.8,-47,'61.6  arm fork',f1=-12,f2=-12,tside=-1)
    d.dim_v(-31,22.1,163,'53.1  head',f1=157,f2=157)
    d.dim_v(-15.15,15.15,133,'30.3  PA–PB',f1=150,f2=150,tside=-1)
    d.pivot((150,-15.15),'PA',3.4,-3.6); d.pivot((150,15.15),'PB',3.4,3.6)
    for n,pt,lab in ((1,(-36,-14),(-36,-40)),(3,(40,0),(40,-44)),(5,(100,12),(104,-44)),(6,(140,-15),(130,-44)),(7,(190,-55),(196,-66)),(8,(190,55),(196,66))):
        d.leader(lab,pt); d.badge(lab,n)
    svg=d.svg(); vbw=d.vb()[2]
    key='<div class="abs" style="left:11mm;right:11mm;top:164mm;display:grid;grid-template-columns:repeat(3,1fr);gap:8mm">'+\
    '<div><div class="h2">Footprint</div><div class="note">The whole mechanism sits in one vertical plane (the centre line). The widest rigid part is the <b>arm fork, 61.6 mm</b>, which straddles the lift servo (case 40 × 20 mm, 51.6 mm with both discs).</div></div>'+\
    '<div><div class="h2">Gripper pivots</div><div class="note">The claws turn on PA and PB, <b>30.3 mm apart</b> (±15.15 from the centre line), and are meshed by a gear on each knuckle. One servo opens and closes both.</div></div>'+\
    '<div><div class="h2">Claw span</div><div class="note">Open at −30° the claws are <b>124.2 mm</b> wide overall, with 93.5 mm between the tips. Closed (+5.34°) the pair is 73.0 mm wide.</div></div></div>'
    return frame(5,'l','Plan view','Dimensions · seen from above',f'<div class="abs" style="left:{f(centre_x(0,k,vbw))}mm;top:27mm">{svg}</div>'+key,'1 : 1.25')

# ------------------------------------------------------------------ 06 front + base
def pg_front():
    k=0.95; d=Dwg(k,(-72,72,-62,42),margin=(18,22,18,12)); d.image('img/front.png')
    d.line((-70,0),(70,0),0.15,'#9aa7af',dash='4 1.5 1 1.5')
    d.dim_u(-36.5,36.5,-70,'73.0  claws closed',f1=-40,f2=-40,tpos=-1.6)
    d.dim_v(-51,31.6,-78,'82.6  total height',f1=-36.5,f2=-36.5,tside=-1)
    d.dim_v(-51,0,76,'51  S1 above the car plate',f1=36,f2=36)
    d.pivot((0,0),'S1',3.8,3.8)
    svg=d.svg()
    k2=1.15; b=Dwg(k2,(-50,14,-30,30),margin=(16,14,18,8)); b.image('img/template.png')
    for h in ((-37.5,-16),(-37.5,16),(-14,-18),(-14,18)): b.circle(h,1.7,0.3,DIM,'none'); b.cross(h,3.6,0.2,DIM)
    b.dim_v(-16,16,-44,'32',f1=-37.5,f2=-37.5,tside=-1)
    b.dim_v(-18,18,-5,'36',f1=-14,f2=-14,tside=1)
    b.dim_u(-37.5,-14,-27,'23.5',f1=-16,f2=-18,tpos=-1.7)
    b.dim_u(-42,7,27,'49',f1=23,f2=23)
    b.dim_v(-23,23,-48.5,'46',f1=-42,f2=-42,tside=-1)
    b.line((0,-29),(0,29),0.18,'#7d8a92',dash='3 1 1 1'); b.text((0,31.6),'S1 axis',2.3,'#6a7a86',halo=False)
    svg2=b.svg()
    notes='<div class="note" style="margin-top:3mm">Four <b>Ø3.4</b> holes, countersunk from above for flat-head <b>M3 × 12</b>, nuts under the car plate. They sit clear of the servo cup, so one straight Phillips #1 reaches all four. Floor is 3 mm thick. <b>A 1 : 1 drilling template is sheet 11.</b></div>'
    body=f'''<div class="abs" style="left:11mm;top:27mm"><div class="h2">Front view</div>{svg}
<div class="note" style="margin-top:3mm;max-width:150mm">Seen from +x (the claw end), claws closed at +5.34°. The footprint on the car plate is <b>49 × 46 mm</b>; the arm fork is 61.6 mm wide around the servo.</div></div>
<div class="abs" style="left:176mm;top:27mm;width:112mm"><div class="h2">Base · car holes</div>{svg2}{notes}</div>'''
    return frame(6,'l','Front view & base','Dimensions · from the claw end, and the car holes',body,'front 1:1.05 · base 1:0.87')

# ------------------------------------------------------------------ 07 claw
def contact_pts(D,cx,phi):
    psi=268.0+phi; r=D/2; A=[]
    for dd in (45,-45):
        a=math.radians(psi+dd); A.append((cx+r*math.cos(a),r*math.sin(a)))
    A=[(x,-abs(y)) for x,y in A]; B=[(x,-y) for x,y in A]
    return A+B
def pg_claw():
    k=0.88; d=Dwg(k,(-30,100,-72,72),margin=(8,22,12,8)); d.image('img/claw_open.png')
    d.line((-28,0),(98,0),0.15,'#9aa7af',dash='4 1.5 1 1.5')
    d.pivot((0,-15.15),'PA',4,-3.6); d.pivot((0,15.15),'PB',4,3.6)
    d.dim_v(-15.15,15.15,-21,'30.3',f1=0,f2=0,tside=-1)
    d.dim_v(-62.1,62.1,-26,'124.2  overall, open',f1=-12,f2=-12,tside=-1)
    d.dim_v(-46.7,46.7,97,'93.5  between the tips',f1=76,f2=76)
    d.dim_u(-12.4,74.7,-67,'87.1  length, hub to tip',f1=-52,f2=-46.7,tpos=-1.6) if False else None
    svg=d.svg()
    def panel(tag,D,cx,phi):
        q=Dwg(0.5,(-30,100,-72,72),margin=(2,2,2,2)); q.image(f'img/claw_{tag}.png')
        q.circle((cx,0),D/2,0.3,'#2a7da0','#9fd3f0',fop=0.30)
        for p in contact_pts(D,cx,phi): q.circle(p,1.7,0.25,'#fff','#c0392b')
        q.text((cx,0),f'Ø{D}',4.2,'#1d5f7d',weight=700)
        return q.svg()
    p48=panel('d48',48,47.84,-2.32); p59=panel('d59',59,51.38,-11.2)
    rows=''.join(f'<tr><td class="n">{r["D"]}</td><td class="n">{r["phi"]:+.1f}°</td><td class="n">{r["pad_gap_mm"]:.1f}</td></tr>' for r in M['VJAW']['table'] if r['D'] in (44,46,48,50,52,55,58,59,60,62,65,66))
    body=f'''<div class="abs" style="left:11mm;top:26mm"><div class="h2">Crab claws · open at −30°</div>{svg}</div>
<div class="abs" style="left:152mm;top:27mm;width:135mm;display:grid;grid-template-columns:1fr 1fr;gap:3mm">
 <div><div class="h2">200 ml · Ø48</div>{p48}<div class="note mono" style="font-size:2.2mm">claw −2.3° · tips 20.5 mm</div></div>
 <div><div class="h2">330 ml · Ø59</div>{p59}<div class="note mono" style="font-size:2.2mm">claw −11.2° · tips 44.5 mm</div></div></div>
<div class="abs" style="left:152mm;top:120mm;width:62mm"><div class="h2">Angle by bottle</div><table><tr><th class="n">Ø mm</th><th class="n">claw</th><th class="n">tips mm</th></tr>{rows}</table></div>
<div class="abs" style="left:222mm;top:120mm;width:65mm"><div class="h2">How it holds</div><div class="note">Each claw is a curved finger with teeth on the inside. The teeth form a <b>90° V</b> (faces at ±45°), like a machinist's V-block. Two facing V's hold a round bottle on <b>four lines</b> (red dots) and centre it, so <b>one claw shape fits 44 – 66 mm</b>: 200 ml (Ø46–50), 330 ml (Ø58–61) and 65 mm cans.<br><br>Fully closed (+5.34°) the tips meet and pinch small things. Each claw is 11 cm³ of TR300 (about 13 g).</div></div>'''
    return frame(7,'l','Crab claw','Dimensions · the toothed clamp in plan',body,'claw 1:1.14 · panels 1:2')
