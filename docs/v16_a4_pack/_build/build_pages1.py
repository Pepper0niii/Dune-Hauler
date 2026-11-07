from build_head import *

# ------------------------------------------------------------------ 01 cover
def pg_cover():
    hj=json.load(open(f'{BUILD}/img/hero.json')); W=138; H=W*hj['H']/hj['W']
    stats=[('2','servos','DSServo RDS3225 · lift + grip'),('6 + 1','printed parts','+ fit-test coupon'),('74.4 cm³','TR300 resin','no silicone needed'),
           ('8 · 22 · 10','bearings · screws · nuts','3×8×3 · M3 flat-head'),('Ø44–66','mm bottles','200 ml, 330 ml, 65 mm cans'),('183.3 mm','reach at the pick','arm travel ±45°')]
    st=''.join(f'<div style="border-top:.5mm solid #14212b;padding-top:1.6mm"><div style="font-size:5.6mm;font-weight:800;letter-spacing:-.01em">{a}</div><div style="font-size:2.7mm;font-weight:600">{b}</div><div style="font-size:2.3mm;color:#5a6a76">{c}</div></div>' for a,b,c in stats)
    toc=[('02','Overview — the arm, named'),('03','Exploded view'),('04','Side elevation'),('05','Plan view'),('06','Front view & base holes'),('07','Crab claw'),('08','Motion envelope'),('09','How the clamp feels'),('10','Build sheet — parts, hardware, steps'),('11','1 : 1 mounting template')]
    tc=''.join(f'<div style="display:flex;gap:2.4mm;padding:.9mm 0;border-bottom:.15mm solid #d5dbde;font-size:2.7mm"><span class="mono" style="color:#e8873a;font-weight:700">{a}</span>{b}</div>' for a,b in toc)
    body=f'''<div class="abs" style="left:11mm;right:11mm;top:22mm">
 <div style="font-size:3mm;letter-spacing:.3em;font-weight:700;color:#5a6a76">SCHEMATIC PACK · A4 · PRINT AT 100 %</div>
 <div style="display:flex;align-items:baseline;gap:5mm;margin-top:2mm"><div style="font-size:30mm;font-weight:800;letter-spacing:-.05em;line-height:.9;color:#e8873a">v16</div>
 <div style="font-size:8.2mm;font-weight:800;line-height:1.08;letter-spacing:-.01em">Fixed-base arm<br>with the crab-claw clamp</div></div>
 <div class="note" style="margin-top:3mm;font-size:3mm;max-width:150mm">Design B: <b>no swivel</b> — two servos, a base screwed to the car — with the toothed <b>crab claws</b>, not the silicone fingers. Every drawing in this pack is projected from the real v16 meshes in the repo, not redrawn by hand.</div></div>
<div class="abs" style="left:36mm;top:70mm"><img src="img/hero.png" style="width:{W}mm;height:{H:.1f}mm;display:block"></div>
<div class="abs mono" style="left:13mm;top:{70+H+1:.0f}mm;font-size:2.4mm;color:#6a7a86">Pick pose: arm at −35°, claws closed on a 330 ml bottle (Ø59, claws −11.2°).</div>
<div class="abs" style="left:11mm;right:11mm;top:{70+H+8:.0f}mm;display:grid;grid-template-columns:repeat(3,1fr);gap:3mm 6mm">{st}</div>
<div class="abs" style="left:11mm;right:11mm;top:{70+H+43:.0f}mm;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(5,auto);grid-auto-flow:column;gap:0 10mm">{tc}</div>'''
    return frame(1,'p','Cover','Schematic pack for v16, Design B',body,'—')

# ------------------------------------------------------------------ 02 overview
def pg_overview():
    c=cam_load('overview'); wmm=205; kp=wmm/c['W']; Hm=c['H']*kp
    P=pose(-8,-30); ho=P['_ho']
    def pick(part,box,fn=min):  # choose vertices of a part inside a world box, return the camera-nearest ones' mean
        t=P[part][0].reshape(-1,3); lo=np.array(box[0::2]);hi=np.array(box[1::2])
        m=np.all((t>=lo)&(t<=hi),1); v=t[m]
        if len(v)==0: return t.mean(0)
        dep=(v-c['C'])@(-np.cross(c['R'],c['U']))  # forward
        return v[np.argsort(dep)[:max(3,len(v)//10)]].mean(0)
    anc={1:pick('base',(-42,-10,-23,-10,-50,-20)),2:pick('lift_servo',(-30,10,-26,26,0,10)),3:pick('arm',(40,70,-31,-20,-12,12)),
         4:pick('follower',(40,70,-6,0,-47,-33)),5:pick('head',(95,130,-31,-10,0,28)),6:pick('grip_servo',(120,160,-26,-5,10,31.6)),
         7:pick('jaw_l',(130,190,-62,-20,-40,-20)),8:pick('jaw_r',(130,190,20,62,-40,-20))}
    off={1:(-55,60),2:(-20,-95),3:(-30,-120),4:(30,150),5:(120,-80),6:(165,-110),7:(-90,110),8:(135,-95)}
    d=Dwg(kp,(0,c['W'],0,c['H']),margin=(0,0,0,0)); d.image('img/overview.png')
    lines=''
    for n,p in anc.items():
        x,y=cpx(c,p); ox,oy=off[n]; bx,by=x+ox,y+oy
        d.line((x,c['H']-y),(bx,c['H']-by),0.25); d.circle((x,c['H']-y),d.mm(0.6),0.1,INK,INK); d.badge((bx,c['H']-by),n,r=3.0,size=3.6)
    svg=d.svg()
    leg=''.join(f'<div style="display:flex;gap:2.6mm;align-items:flex-start;padding:1.6mm 0;border-bottom:.15mm solid #d5dbde"><span class="bd" style="width:5.2mm;height:5.2mm;line-height:5.2mm;font-size:3mm;flex:none">{n}</span><div><div style="font-weight:700;font-size:3mm">{PARTS[n]}</div><div class="note" style="font-size:2.4mm;color:#5a6a76">{PARTSUB[n]}</div></div></div>' for n in PARTS)
    body=f'''<div class="abs" style="left:9mm;top:24mm">{svg}</div>
<div class="abs" style="left:218mm;right:11mm;top:26mm"><div class="h2">Parts</div>{leg}
<div class="note" style="margin-top:4mm"><b>Two joints do all the work.</b> The lift servo (2) swings the arm (3) up and down; the grip servo (6) opens and closes both claws through two meshed gears. Everything else is passive: the follower (4) is a second link that keeps the head (5) level.</div></div>
<div class="abs" style="left:11mm;right:11mm;top:{24+Hm+4:.0f}mm;display:grid;grid-template-columns:repeat(3,1fr);gap:8mm">
<div><div class="h2">Colour code</div><div class="note">Grey = base and head. Teal = arm and follower. Orange = claws. Black = servos. Shown with the arm at −8° and the claws open at −30°.</div></div>
<div><div class="h2">Joints</div><div class="note">S1 lift servo, S2 follower pivot, G1 and G2 on the head, PA and PB the claw pivots. Three hinges (S2, G1, G2) and the right-claw pivot run on 3×8×3 bearings with M3 pins.</div></div>
<div><div class="h2">Hardware count</div><div class="note">8 bearings, 22 countersunk M3 screws, 10 nuts, no washers. The full list and the assembly steps are on sheet 10.</div></div></div>'''
    return frame(2,'l','Overview','The arm, named',body,'iso, not to scale')

# ------------------------------------------------------------------ 03 exploded
def pg_exploded():
    from renders import EXPL
    c=cam_load('exploded'); wmm=200; kp=wmm/c['W']; Hm=c['H']*kp
    P=pose(0,-20)
    cen={1:('base',(-30,-10,-23,-10,-50,-20)),2:('lift_servo',(-30,10,-26,0,0,10)),3:('arm',(70,100,-31,-26,-12,12)),4:('follower',(30,60,-6,0,-47,-33)),
         5:('head',(95,130,-31,-10,0,28)),6:('grip_servo',(120,160,-26,-5,10,31.6)),7:('jaw_l',(120,170,-62,-20,-40,-20)),8:('jaw_r',(120,170,20,62,-40,-20))}
    EK={1:'base',2:'lift_servo',3:'arm',4:'follower',5:'head',6:'grip_servo',7:'jaw_l',8:'jaw_r'}
    d=Dwg(kp,(0,c['W'],0,c['H']),margin=(0,0,0,0)); d.image('img/exploded.png')
    off={1:(-70,50),2:(-40,-80),3:(-60,-60),4:(60,95),5:(-90,10),6:(95,-45),7:(-70,60),8:(80,70)}
    for n,(nm,box) in cen.items():
        t=P[nm][0].reshape(-1,3)+np.array(EXPL[nm]); lo=np.array(box[0::2])+np.array(EXPL[nm]); hi=np.array(box[1::2])+np.array(EXPL[nm])
        m=np.all((t>=lo)&(t<=hi),1); v=t[m] if m.any() else t
        dep=(v-c['C'])@(-np.cross(c['R'],c['U'])); p=v[np.argsort(dep)[:max(3,len(v)//10)]].mean(0)
        x,y=cpx(c,p); ox,oy=off[n]; bx,by=x+ox,y+oy
        d.line((x,c['H']-y),(bx,c['H']-by),0.25); d.circle((x,c['H']-y),d.mm(0.6),0.1,INK,INK); d.badge((bx,c['H']-by),n,r=3.0,size=3.6)
    svg=d.svg()
    V=R['volumes_cm3']
    rows=[(1,'base_fixed','16.0','66.8 × 50.3 × 53.9'),(2,'— (RDS3225)','','40 × 20 case'),(3,'arm','11.4','119.8 × 38.7 × 87.3'),(4,'follower','4.3','102.9 × 27.9 × 63.8'),
          (5,'head','20.4','75.0 × 53.1 × 68.4'),(6,'— (RDS3225)','','40 × 20 case'),(7,'jaw_left (crab)','11.0','69.7 × 41.9 × 81.7'),(8,'jaw_right (crab)','11.3','70.7 × 41.6 × 82.7')]
    tb=''.join(f'<tr><td><span class="bd">{n}</span></td><td>{PARTS[n]}<div style="font-size:2.1mm;color:#6a7a86" class="mono">{fn}</div></td><td class="n">{v}</td></tr>' for n,fn,v,sz in rows)
    body=f'''<div class="abs" style="left:9mm;top:25mm">{svg}</div>
<div class="abs" style="left:214mm;right:11mm;top:27mm"><div class="h2">Parts · resin</div><table><tr><th></th><th>Part</th><th class="n">cm³</th></tr>{tb}
<tr><td></td><td style="font-weight:700">Printed total</td><td class="n" style="font-weight:700">74.4</td></tr></table>
<div class="note" style="margin-top:4mm">Rigid parts are <b>Phrozen TR300</b> on a resin (MSLA) printer, pre-oriented STLs. The crab claws need <b>no silicone</b>. Print <span class="mono">fit_test</span> first (sheet 10).</div>
<div class="note" style="margin-top:3mm">Parts are pulled apart for clarity, not along exact assembly paths. Servos (2, 6) are bought, not printed.</div></div>'''
    return frame(3,'l','Exploded view','How the parts come apart',body,'iso, not to scale')
