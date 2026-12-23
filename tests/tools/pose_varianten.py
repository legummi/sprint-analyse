"""Varianten des Pose-Schritts außerhalb der App vergleichen (Kasten aus einem App-Lauf, Referenz aus data/clips). Aufruf im Datenordner: pose_varianten.py CLIP-ID …"""
import sys,glob,json,time,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import referenz as R, cv2, numpy as np
O=lambda n:glob.glob(f'modelle/{n}*/**/*.onnx',recursive=True)[0]
S=R.Posenmodell(O('rtmpose-s'),'cpu',(192,256)); M=R.Posenmodell(O('rtmpose-m'),'cpu',(192,256))
FL=[0,2,1,4,3,6,5,8,7,10,9,12,11,14,13,16,15,17,18,19,21,20,23,22,25,24]
def roh(m,img,box,pad=1.25,flip=False):
    a,k,c=m.ausschnitt(img,box,pad); x=((a[:,:,::-1]-m.MEAN)/m.STD).transpose(2,0,1)[None].astype(np.float32)
    r=m.s.run(None,{m.i:x}); X,Y=r[0][0],r[1][0]
    if flip:
        q=m.s.run(None,{m.i:x[:,:,:,::-1].copy()}); X=(X+np.roll(q[0][0][FL][:,::-1],0,1))/2; Y=(Y+q[1][0][FL])/2
    return X,Y,k,c,m.wh
def les(X,Y,k,c,wh): p=np.stack([X.argmax(1),Y.argmax(1)],1)/2.0; return (p-np.array(wh)/2)*k+c, np.minimum(X.max(1),Y.max(1))
def kb(p,v,b):
    q=p[v>.3]
    if len(q)<12: return b
    x0,y0=q.min(0);x1,y1=q.max(0);h=y1-y0; return [x0-.04*h,y0-.04*h,x1+.04*h,y1+.04*h]
V={'s':lambda i,b:les(*roh(S,i,b)),'s flip':lambda i,b:les(*roh(S,i,b,flip=True)),'s pad1.1':lambda i,b:les(*roh(S,i,b,1.1)),'s pad1.4':lambda i,b:les(*roh(S,i,b,1.4)),
 's 2x Kasten':lambda i,b:(lambda q:les(*roh(S,i,kb(*q,b))))(les(*roh(S,i,b))),'m':lambda i,b:les(*roh(M,i,b)),'m flip':lambda i,b:les(*roh(M,i,b,flip=True))}
B=[13,14,15,16,24,25,20,21]
res={k:{} for k in V}; T={k:0 for k in V}; N=0
for id in sys.argv[1:]:
    ref=json.load(open(f'wz/tests/data/clips/{id}.ref.json')); d=json.load(open(f'ergebnisse/s3a/{id}.diag.json')); W,H=ref['W'],ref['H']; i0=d.get('i0Frame',0); step=max(1,ref['frames']//130)
    cap=cv2.VideoCapture(f'videos/clips/{id}.mp4'); E={k:[] for k in V}; SWP={k:[0,0] for k in V}
    for i in range(ref['frames']):
        ok,img=cap.read()
        if not ok: break
        if i%step or not ref['pose'][i] or not ref['box'][i] or any(a<=i<=b for a,b in ref.get('unsicher') or []): continue
        ks=d['kaesten'][i-i0] if 0<=i-i0<len(d['kaesten']) else None
        if not ks or not d['frames'][i-i0]: continue
        rb=np.array(ref['box'][i])*[W,H,W,H]; u=R.iou(rb,ks)[0]; j=int(u.argmax())
        if u[j]<.5: continue
        g=np.array(ref['pose'][i],float); gp=g[:,:2]*[W,H]; h=rb[3]-rb[1]; N+=1
        for k,f in V.items():
            t=time.time(); p,v=f(img,ks[j]); T[k]+=time.time()-t
            for q in B:
                if g[q,2]>=.4: E[k].append(100*np.hypot(*(p[q]-gp[q]))/h)
            if min(g[13:17,2])>=.4 and np.mean([np.hypot(*(gp[13]-gp[14])),np.hypot(*(gp[15]-gp[16]))])/h>.08:
                a=sum(np.hypot(*(p[q]-gp[q])) for q in (13,14,15,16)); b=sum(np.hypot(*(p[q]-gp[o])) for q,o in ((13,14),(14,13),(15,16),(16,15))); SWP[k][1]+=1; SWP[k][0]+=b<.6*a
    for k in V: res[k][id]=(np.median(E[k]),np.percentile(E[k],90),np.percentile(E[k],98),100*SWP[k][0]/max(1,SWP[k][1]))
for k in V:
    a=np.array(list(res[k].values())); print(f'{k:12s}',np.round(a.mean(0),1),'ms',round(1000*T[k]/N),'| 90%:',' '.join(f'{x:.1f}' for x in a[:,1]),flush=True)
