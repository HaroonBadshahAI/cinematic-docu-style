#!/usr/bin/env python3
"""bvh2vrm.py IN.bvh OUT.json [--start S] [--end S] [--fps 24] [--vrm 0|1]
Turn a recorded motion (CMU / cgspeed BVH skeleton) into local rotations for VRM normalized humanoid bones.
OUT: {"fps","n","hip":[rest height, scale applied in the page],"pos":[[dx,dy,dz]...] in leg lengths,"rot":{bone:[[x,y,z,w]...]}}
The first frame faces +Z and starts at x=z=0. vrm 0 models are turned 180 degrees about Y, so x and z are mirrored for them."""
import sys,json,argparse,numpy as np
A=argparse.ArgumentParser(); A.add_argument("src"); A.add_argument("out"); A.add_argument("--start",type=float,default=0); A.add_argument("--end",type=float,default=1e9); A.add_argument("--fps",type=float,default=24); A.add_argument("--vrm",type=int,default=0); a=A.parse_args()
MAP=dict(hips="Hips",spine="LowerBack",chest="Spine",upperChest="Spine1",neck="Neck",head="Head")
for s,S in(("left","Left"),("right","Right")): MAP.update({s+"Shoulder":S+"Shoulder",s+"UpperArm":S+"Arm",s+"LowerArm":S+"ForeArm",s+"Hand":S+"Hand",s+"UpperLeg":S+"UpLeg",s+"LowerLeg":S+"Leg",s+"Foot":S+"Foot"})
PAR=dict(spine="hips",chest="spine",upperChest="chest",neck="upperChest",head="neck")
for s in("left","right"): PAR.update({s+"Shoulder":"upperChest",s+"UpperArm":s+"Shoulder",s+"LowerArm":s+"UpperArm",s+"Hand":s+"LowerArm",s+"UpperLeg":"hips",s+"LowerLeg":s+"UpperLeg",s+"Foot":s+"LowerLeg"})
t=open(a.src).read().split(); i=0; J=[]; st=[]; cur=None
while t[i]!="MOTION":
    w=t[i]
    if w in("ROOT","JOINT"): J.append(dict(name=t[i+1],par=st[-1] if st else -1,off=None,ch=[])); cur=len(J)-1; i+=2; continue
    if w=="End": J.append(dict(name="end",par=st[-1],off=None,ch=[])); cur=len(J)-1; i+=2; continue
    if w=="{": st.append(cur)
    elif w=="}": st.pop()
    elif w=="OFFSET": J[st[-1]]["off"]=np.array(list(map(float,t[i+1:i+4]))); i+=4; continue
    elif w=="CHANNELS": n=int(t[i+1]); J[st[-1]]["ch"]=t[i+2:i+2+n]; i+=2+n; continue
    i+=1
nf=int(t[i+2]); dt=float(t[i+5]); D=np.array(list(map(float,t[i+6:])),float).reshape(nf,-1)
def ax(k,deg):
    r=np.radians(deg); c,s=np.cos(r),np.sin(r); o=np.zeros((len(r),3,3)); o[:]=np.eye(3)
    x,y={"X":(1,2),"Y":(2,0),"Z":(0,1)}[k]; o[:,x,x]=c;o[:,x,y]=-s;o[:,y,x]=s;o[:,y,y]=c; return o
D=D[max(1,int(a.start/dt)):int(min(nf,a.end/dt))]        # frame 0 of these files is a calibration T-pose
k=np.round(np.arange(0,len(D)*dt,1/a.fps)/dt).astype(int); D=D[k[k<len(D)]]; N=len(D); W={}; P={}; c=0
for j,q in enumerate(J):
    R=np.repeat(np.eye(3)[None],N,0); T=np.repeat(q["off"][None],N,0)
    for ch in q["ch"]:
        v=D[:,c]; c+=1
        if ch.endswith("position"): T[:,"XYZ".index(ch[0])]=v
        else: R=R@ax(ch[0],v)
    if q["par"]<0: W[j],P[j]=R,T
    else: W[j]=W[q["par"]]@R; P[j]=P[q["par"]]+np.einsum("nij,nj->ni",W[q["par"]],T)
ix={q["name"]:j for j,q in enumerate(J)}
def kid(n): return next((q["off"] for q in J if q["par"]==ix[n] and np.linalg.norm(q["off"])>1e-6),None)
def al(u,v):                                               # smallest rotation taking u to v
    u,v=u/np.linalg.norm(u),v/np.linalg.norm(v); x=np.cross(u,v); d=u@v; K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]); return np.eye(3)+K+K@K/(1+d)
f=W[ix["Hips"]][:max(1,N//10)]@np.array([0,0,1.]); f=f.mean(0); yaw=np.arctan2(f[0],f[2]); Y=ax("Y",np.array([-np.degrees(yaw)]))[0]
G={}
for b,n in MAP.items():
    C=np.eye(3); s=1 if b.startswith("left") else -1
    if any(q in b for q in("UpperArm","LowerArm")): C=al(np.array([s,0,0.]),kid(n))
    elif "Hand" in b: C=al(np.array([s,0,0.]),kid(n.replace("Hand","ForeArm")))
    elif "UpperLeg" in b or "LowerLeg" in b: C=al(np.array([0,-1.,0]),kid(n))
    G[b]=Y@W[ix[n]]@C
def quat(R):
    o=np.zeros((len(R),4)); w=np.sqrt(np.maximum(0,1+R[:,0,0]+R[:,1,1]+R[:,2,2]))/2; x=np.sqrt(np.maximum(0,1+R[:,0,0]-R[:,1,1]-R[:,2,2]))/2; y=np.sqrt(np.maximum(0,1-R[:,0,0]+R[:,1,1]-R[:,2,2]))/2; z=np.sqrt(np.maximum(0,1-R[:,0,0]-R[:,1,1]+R[:,2,2]))/2
    x=np.copysign(x,R[:,2,1]-R[:,1,2]); y=np.copysign(y,R[:,0,2]-R[:,2,0]); z=np.copysign(z,R[:,1,0]-R[:,0,1]); o=np.stack([x,y,z,w],1); o/=np.linalg.norm(o,axis=1,keepdims=True)
    for m in range(1,len(o)):
        if o[m]@o[m-1]<0: o[m]*=-1
    return o
rot={}
for b in MAP:
    L=G[b] if b=="hips" else np.transpose(G[PAR[b]],(0,2,1))@G[b]; q=quat(L)
    if a.vrm==0: q[:,0]*=-1; q[:,2]*=-1
    rot[b]=q.round(5).tolist()
leg=np.linalg.norm(kid("LeftUpLeg"))+np.linalg.norm(kid("LeftLeg")); hp=P[ix["Hips"]]@Y.T; floor=min(np.percentile(P[ix[x]][:,1],2) for x in("LeftToeBase","RightToeBase","LeftFoot","RightFoot")); pos=(hp-[hp[0,0],floor,hp[0,2]])/leg
json.dump(dict(fps=a.fps,n=N,pos=pos.round(5).tolist(),rot=rot),open(a.out,"w")); print(a.out,N,"frames %.1fs"%(N/a.fps),"travel %.2f legs"%np.linalg.norm(pos[-1,[0,2]]),"hip %.2f-%.2f"%(pos[:,1].min(),pos[:,1].max()))
