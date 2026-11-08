from build_pages3 import *

# ------------------------------------------------------------------ 10 build sheet
def pg_build():
    V=R['volumes_cm3']
    prints=[('fit_test.stl','PRINT FIRST — shrinkage + fit coupon','81.0 × 35.9 × 60.4',V['fit_test']),
            ('base.stl','base_fixed · shoulder cup + follower clevis, 4 car holes','66.8 × 50.3 × 53.9',V['base_fixed']),
            ('arm.stl','fork on both lift discs → beam → G1 boss','119.8 × 38.7 × 87.3',V['arm']),
            ('follower.stl','parallel link S2 → G2','102.9 × 27.9 × 63.8',V['follower']),
            ('head.stl','grip-servo cup, G1/G2 clevis, jaw_right clevis','75.0 × 53.1 × 68.4',V['head']),
            ('gripper_teeth/jaw_left.stl','crab claw, on the grip servo disc','69.7 × 41.9 × 81.7',V['jaw_l_t']),
            ('gripper_teeth/jaw_right.stl','crab claw, on 2 bearings','70.7 × 41.6 × 82.7',V['jaw_r_t'])]
    pr=''.join(f'<tr><td class="mono" style="font-size:2.3mm">{a}</td><td>{b}</td><td class="n mono" style="font-size:2.3mm">{c}</td><td class="n">{d:.1f}</td></tr>' for a,b,c,d in prints)
    hw=[('2 ×','DSServo RDS3225','lift (S1) and grip, each with its 2 round metal discs'),
        ('8 ×','Ball bearing 3×8×3','VT-1666 · QAR 3 each'),
        ('10 ×','M3 flat-head, 8 mm','VT-4025 · 8 on the lift discs + 2 set screws'),
        ('8 ×','M3 flat-head, 12 mm','VT-4026 · 4 left claw + 4 base to car'),
        ('4 ×','M3 flat-head, 20 mm','VT-4028 · hinges S2, G1, G2 + right claw'),
        ('10 ×','M3 hex nut','VT-1327 · 4 hinges, 2 set screws, 4 car'),
        ('1 ×','Phillips #1, long','PH1 × 150 mm: reaches the car screws'),
        ('1 ×','6.0–6.8 V BEC, ≥ 6 A','+ Arduino / ESP32, firmware/clamp_arm_v16')]
    hwr=''.join(f'<tr><td class="n" style="white-space:nowrap;font-weight:700">{a}</td><td style="font-weight:600;white-space:nowrap">{b}</td><td style="color:#4a5a66">{c}</td></tr>' for a,b,c in hw)
    fits=[('Bearing pocket','Ø8.15 × 3.0, 0.4 lead-in','3×8×3 bearing'),('Bore between bearings','Ø6.6','clears shields'),('Inner-ring rings','Ø4.2 × 0.2','touch inner ring only'),
          ('Side gap at pivots','0.2','never rubs'),('M3 clearance','Ø3.4','M3 screw Ø3.0'),('Countersink','Ø6.3, 90°','flat head Ø5.5–6.0'),
          ('Nut pocket','5.7 A/F × 2.6','M3 nut 5.5 × 2.4'),('Servo cup','40.4 × 20.4','RDS3225 40 × 20'),('Disc gauge, inside','51.60','must match your servo'),('Gear mesh','0.25 thin, +0.3','≈ 0.7 backlash')]
    ft=''.join(f'<tr><td>{a}</td><td class="mono" style="font-size:2.3mm">{b}</td><td style="color:#4a5a66">{c}</td></tr>' for a,b,c in fits)
    steps=[('Bearings','Press one 3×8×3 into each side of every boss: both ends of the follower, the arm’s G1 boss (2 each) and jaw_right (one in the bottom of the knuckle, one in the top). Flat screwdriver handle, a drop of CA if loose.'),
           ('Centre the servos','1500 µs, then fit both metal discs on each servo with their centre screws.'),
           ('Base to the car','4 × M3 × 12, heads in the floor’s cones, nuts under the plate. Do this <b>before</b> the lift servo goes in, so a straight screwdriver reaches all four.'),
           ('Lift servo + arm','Slide the servo’s far end into the base cup, tighten the set screw. Screw the arm’s two plates to the two discs, 4 × M3 × 8 each, with the arm horizontal.'),
           ('Follower','Nut into the hex pocket on the S2 cheek; M3 × 20 through the cone on the other cheek and both bearings. Snug: bearings turn, the screw doesn’t.'),
           ('Head','Grip servo into the head’s cup (shaft down) + set screw. jaw_right: nut into the column slot, jaw_right between column and lower arm, M3 × 20 up from below. jaw_left: mirror-image to jaw_right, 4 × M3 × 12 from below into the output disc.'),
           ('Head onto the arm','Nuts in the hex pockets; M3 × 20 through the head’s G1 cheeks and the arm’s bearings, and through the G2 cheeks and the follower’s bearings.')]
    st=''.join(f'<div style="display:flex;gap:2.2mm;margin-bottom:2.4mm;break-inside:avoid"><span class="bd" style="width:5mm;height:5mm;line-height:5mm;flex:none;background:#e8873a">{i+1}</span><div class="note"><b>{a}.</b> {b}</div></div>' for i,(a,b) in enumerate(steps))
    body=f'''<div class="abs" style="left:11mm;right:11mm;top:23mm"><div class="h2">Print list · Phrozen TR300 · pre-oriented STLs, auto-supports (medium)</div>
<table><tr><th>File</th><th>What it is</th><th class="n">mm</th><th class="n">cm³</th></tr>{pr}<tr><td></td><td style="font-weight:700">Kit total without fit_test</td><td></td><td class="n" style="font-weight:700">74.4</td></tr></table>
<div class="note" style="margin-top:1.6mm"><b>Print fit_test first</b> (15 min). Crossbar to block end is drawn 62.00 mm (X/Y), gauge pads 56.60 mm outside (Z): scale = drawn ÷ measured × 100 %. Bearing pockets 8.05 / 8.15 / 8.25 (parts use the middle one). About 100 ml of resin with supports, no silicone.</div></div>
<div class="abs" style="left:11mm;width:92mm;top:92mm"><div class="h2">Hardware · fixed build</div><table>{hwr}</table>
<div class="note" style="margin-top:1.6mm">22 screws, 10 nuts, <b>no washers</b>: every screw is a countersunk M3 and no screw head or nut ever touches a bearing. Bearings, screws, nuts: one shop, <b>Voltaat</b> (Doha), about QAR 32.</div></div>
<div class="abs" style="left:107mm;right:11mm;top:92mm"><div class="h2">Fits</div><table><tr><th>Interface</th><th>Printed (mm)</th><th>Takes</th></tr>{ft}</table></div>
<div class="abs" style="left:11mm;right:11mm;top:170mm"><div class="h2">Assembly</div><div style="columns:2;column-gap:7mm">{st}</div></div>
<div class="abs" style="left:11mm;right:11mm;top:236mm;display:grid;grid-template-columns:repeat(3,1fr);gap:7mm">
 <div><div class="h2">After printing</div><div class="note">Wash, remove supports, clear every hole, bearing pocket and gear tooth with a pick, then cure 15 min dry, no heat. Rock the claws through their full range by hand: they should swing freely with a little play. A little PTFE dry lube on the claw teeth is optional.</div></div>
 <div><div class="h2">Firmware</div><div class="note">Set <span class="mono">HAS_SWIVEL = false</span> and <span class="mono">TEETH = true</span>. Then <span class="mono">D 59</span> closes on a 330 ml bottle and <span class="mono">D 48</span> on a 200 ml bottle. Centre both servos (1500 µs) before the discs go on.</div></div>
 <div><div class="h2">Mount it</div><div class="note">Drill the car plate with the <b>1 : 1 template on sheet 11</b>. Bolt the base down <b>before</b> the lift servo goes in.</div></div></div>'''
    return frame(10,'p','Build sheet','Print list, hardware, fits, assembly',body,'—','cad/clamp_arm_v16.py · print_kit/no_swivel (v16)')

# ------------------------------------------------------------------ 11 template
def pg_template():
    d=Dwg(1.0,(-50,14,-30,30),margin=(10,8,10,8)); d.image('img/template.png')
    holes=[(-37.5,-16),(-37.5,16),(-14,-18),(-14,18)]
    for h in holes:
        d.line((-50-8,h[1]),(14+8,h[1]),0.12,'#9aa7af',dash='2 1.2'); d.line((h[0],-38),(h[0],38),0.12,'#9aa7af',dash='2 1.2')
        d.circle(h,1.7,0.35,'#c0392b','#fff',fop=0.0); d.circle(h,3.15,0.2,'#c0392b','none',dash='1 0.8'); d.cross(h,1.2,0.25,'#c0392b')
    d.line((0,-34),(0,34),0.2,'#2a7da0',dash='3 1 1 1'); d.text((0,35.6),'S1 axis',2.5,'#2a7da0',weight=700)
    d.dim_v(-16,16,-46.5,'32',f1=-37.5,f2=-37.5,tside=-1)
    d.dim_v(-18,18,-8,'36',f1=-14,f2=-14,tside=1)
    d.dim_u(-37.5,-14,-23,'23.5',f1=-16,f2=-18,tpos=-1.7)
    d.dim_u(-42,0,-31.5,'42 to the S1 axis',f1=-23,f2=-23,tpos=-1.7) if False else None
    d.dim_u(-37.5,0,31.5,'37.5 to S1 axis',f1=16,f2=16,tpos=1.6)
    d.dim_u(-14,0,-27,'14 to S1 axis',f1=-18,f2=-18,tpos=-1.7) if False else None
    svg=d.svg()
    # arrow: front
    ruler=''.join(f'<line x1="{i*10}" y1="0" x2="{i*10}" y2="{4 if i%5==0 else 2.4}" stroke="#14212b" stroke-width=".25"/>'+(f'<text x="{i*10}" y="8" font-size="2.6" text-anchor="middle" font-family="Inter">{i*10}</text>' if i%2==0 else '') for i in range(0,11))
    body=f'''<div class="abs" style="left:11mm;right:11mm;top:24mm"><div style="font-size:7mm;font-weight:800;letter-spacing:-.01em">1 : 1 drilling template</div>
<div class="note" style="font-size:3mm;margin-top:1.5mm;max-width:175mm">Base footprint seen from above, with the four car-plate holes. <b>Print this sheet at 100 % / “Actual size”</b> (turn off “fit to page”), check the 100 mm bar below, cut out or tape it down, centre-punch through the red crosses and drill <b>Ø3.4</b>; countersink for M3 flat-head screws if the plate is thick.</div></div>
<div class="abs" style="left:{(210-(64+18))/2+0:.1f}mm;top:70mm">{svg}</div>
<div class="abs" style="left:{(210-82)/2+6:.1f}mm;top:70mm;width:0"></div>
<div class="abs" style="left:11mm;right:11mm;top:166mm;display:grid;grid-template-columns:1fr 1fr 1fr;gap:8mm">
 <div><div class="h2">Orientation</div><div class="note">Claws (+x) point to the <b>right</b> of this sheet. The shoulder (S1) axis is the blue dash-dot line, 14 mm ahead of the front hole pair and 37.5 mm ahead of the back pair.</div></div>
 <div><div class="h2">Fasteners</div><div class="note">4 × M3 × 12 flat-head, heads up in the base floor’s cones, <b>nuts under the car plate</b>. The floor is 3 mm, so each M3 × 12 has 9 mm left for the car plate and the nut.</div></div>
 <div><div class="h2">Order</div><div class="note">Bolt the base down <b>before</b> the lift servo goes in: a straight Phillips #1 then reaches all four screws.</div></div></div>
<div class="abs" style="left:11mm;top:216mm"><svg viewBox="0 0 100 10" width="100mm" height="10mm" style="display:block;overflow:visible"><line x1="0" y1="0" x2="100" y2="0" stroke="#14212b" stroke-width=".4"/>{ruler}</svg>
<div class="mono" style="text-align:center;font-size:2.6mm;margin-top:1mm;color:#14212b;font-weight:700">100 mm — this bar must measure exactly 100 mm</div></div>
<div class="abs" style="left:130mm;top:208mm;display:flex;gap:4mm;align-items:flex-start;flex-direction:column"><div style="width:50mm;height:30mm;border:.3mm solid #14212b;position:relative"><div class="mono" style="position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center;font-size:2.6mm;font-weight:700">50 × 30 mm</div></div>
<div class="note mono" style="font-size:2.4mm">this box must measure 50 × 30 mm</div></div>'''
    return frame(11,'p','1 : 1 mounting template','Drill the car plate',body,'1 : 1  (print at 100 %)','cad/clamp_arm_v16.py · make_base(swivel=False) holes')
