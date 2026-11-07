import os, sys, json, math, html
import numpy as np
from dwg import Dwg, INK, DIM, ACC, TEAL, f
from render import pose, report, load, rotxz
M=report(); R=M['report']
BUILD=os.path.dirname(os.path.abspath(__file__))
TOTAL=11
PAL=dict(curious='#2b9fc9',reaching='#e0a21f',careful='#7b6bd6',gotcha='#e8573a',proud='#2fa56a',relieved='#d9708f')

CSS='''
@page land{size:297mm 210mm;margin:0} @page port{size:210mm 297mm;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#fff;color:#14212b;font-family:'Inter',sans-serif;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{position:relative;overflow:hidden;background:#fff;break-after:page;page-break-after:always}
.page.l{page:land;width:297mm;height:210mm}.page.p{page:port;width:210mm;height:297mm}
.hd{position:absolute;left:11mm;right:11mm;top:8mm;display:flex;justify-content:space-between;align-items:flex-end;border-bottom:.35mm solid #14212b;padding-bottom:2mm}
.brand{display:flex;align-items:center;gap:2.4mm;font-weight:800;letter-spacing:.12em;font-size:3.6mm}
.brand i{display:block;width:3.6mm;height:3.6mm;background:#e8873a;border-radius:.7mm}
.chip{font-weight:500;letter-spacing:.02em;font-size:2.7mm;color:#4a5a66;margin-left:3mm}
.ttl{font-weight:700;font-size:4.4mm;letter-spacing:.01em;text-align:right}.ttl small{display:block;font-weight:500;font-size:2.6mm;color:#6a7a86;letter-spacing:.04em}
.ft{position:absolute;left:11mm;right:11mm;bottom:7mm;display:grid;grid-template-columns:1fr .85fr .3fr 2fr .65fr;border:.3mm solid #14212b;font-size:2.35mm}
.ft div{padding:1.3mm 2mm;border-right:.3mm solid #14212b}.ft div:last-child{border:0}.ft b{display:block;font-size:1.9mm;letter-spacing:.1em;color:#6a7a86;font-weight:600;margin-bottom:.4mm}
.mono{font-family:'DejaVu Sans Mono',monospace}
.abs{position:absolute}
table{border-collapse:collapse;width:100%}
th{font-size:2.1mm;letter-spacing:.08em;text-transform:uppercase;text-align:left;color:#5a6a76;font-weight:600;border-bottom:.3mm solid #14212b;padding:.9mm 1.2mm}
td{font-size:2.55mm;padding:.8mm 1.2mm;border-bottom:.15mm solid #cfd6da;vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.h2{font-size:3.2mm;font-weight:700;letter-spacing:.06em;text-transform:uppercase;margin-bottom:1.6mm;display:flex;align-items:center;gap:2mm}
.h2:before{content:"";display:block;width:2.4mm;height:2.4mm;background:#e8873a;border-radius:.5mm}
.note{font-size:2.5mm;line-height:1.45;color:#2c3c48}
.bd{display:inline-block;width:4.2mm;height:4.2mm;border-radius:50%;background:#14212b;color:#fff;font-weight:700;font-size:2.5mm;text-align:center;line-height:4.2mm;margin-right:1.6mm}
'''

def frame(n,orient,title,sub,body,scale,source='out_v16 meshes (cad/clamp_arm_v16.py)',extra_css=''):
    return f'''<section class="page {orient}"><style>{extra_css}</style>
<div class="hd"><div class="brand"><i></i>PROJECT CLAMP<span class="chip">v16 · Design B · no swivel · crab-claw clamp (no silicone)</span></div>
<div class="ttl">{title}<small>{sub}</small></div></div>
{body}
<div class="ft"><div><b>SHEET</b>{n:02d} / {TOTAL:02d} — {title}</div><div><b>SCALE</b>{scale}</div><div><b>UNITS</b>mm</div><div><b>SOURCE</b>{source}</div><div><b>REV</b>v16 · 2026-11-07</div></div></section>'''

def cam_load(name):
    a=np.load(f'{BUILD}/img/{name}_cam.npy'); return dict(R=a[0:3],U=a[3:6],C=a[6:9],W=int(a[9]),H=int(a[10]),s=a[11])
def cpx(c,p):
    p=np.asarray(p,float)-c['C']; return (c['W']/2+c['s']*(p@c['R']), c['H']/2-c['s']*(p@c['U']))

PARTS={1:'Base (fixed)',2:'Lift servo',3:'Arm',4:'Follower',5:'Head',6:'Grip servo',7:'Left claw',8:'Right claw'}
PARTSUB={1:'to the car, 4 × M3',2:'DSServo RDS3225',3:'S1 → G1, 100 mm',4:'S2 → G2, 100 mm',5:'grip servo cup + G1/G2 + jaw_right clevis',6:'DSServo RDS3225',7:'jaw_left · on the servo disc',8:'jaw_right · on 2 bearings'}

