import json, base64, struct, numpy as np, os
ROOT='/home/user/Project-Clamp'
_P=None
def pack():
    global _P
    if _P is None:
        _P={}
        for f in ('parts1','parts2'):
            _P.update(json.load(open(f'{ROOT}/out_v16/viewer/{f}.json')))
    return _P
def report(): return pack()['report']
def load(name):
    b=base64.b64decode(pack()[name]); n=struct.unpack('<I',b[80:84])[0]
    a=np.frombuffer(b[84:84+50*n],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))
    return a['v'].reshape(-1,3,3).astype(np.float64)
if __name__=='__main__':
    for k in pack():
        if k=='report': continue
        t=load(k); print(k,len(t),t.reshape(-1,3).min(0).round(1),t.reshape(-1,3).max(0).round(1))
    r=report()
    for k,v in r.items():
        if k!='report': print(k,v)
    print({k:(v if not isinstance(v,(list,dict)) or len(str(v))<300 else '...') for k,v in r['report'].items()} if 'report' in r else '')
