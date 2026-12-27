#!/usr/bin/env python3
"""orchestra.py PLAN.json OUT.wav  - scores a film scene by scene from its emotions (assets/emotions.json) with a real recorded orchestra.
Needs ORCHESTRA_BANK=/path/bank.pkl (see orchestra_bank.py). A scene may override: "music":{"prog":"Dm Bb","layers":"sr","dyn":[.4,.7],"melody":["solo","A4:2 D5:1 E5:1 F5:4",0.5],"hits":[12.0],"silence":true}
layers: s strings  h high strings  c low cello  b bass  n horn  p piano  q fast piano  r harp  z pizzicato walk  g violin pizzicato  o spiccato drive  O fast spiccato
        x high tremolo (nerves)  y low tremolo (dread)  t low piano toll  k heartbeat  e electronic investigation pulse with clock  d drums
Or import it and write your own cues: S=Score(seconds); S.cue(a,b,"Dm Bb","s",.4,.6); S.mel("solo",a,"A4:2 D5:1"); S.hit(t); S.roll(a,b); S.out()"""
import os,sys,json,pathlib,numpy as np,pickle,itertools,re
from scipy.ndimage import map_coordinates
from scipy.signal import fftconvolve,butter,sosfilt
SR=48000; B=pickle.load(open(os.environ.get("ORCHESTRA_BANK","bank.pkl"),"rb")); rng=np.random.default_rng(11); BT=.625
NAME=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def nm(s): return 12*(int(s[-1])+1)+NAME[s[0]]+(s[1:-1].count("#")-s[1:-1].count("b"))
CH=dict(Dm="D F A",Bb="Bb D F",F="F A C",C="C E G",Gm="G Bb D",A="A C# E",As="A D E",Ds="D E A",D="D F# A",Ed="E G Bb",Bb7="Bb D A",Gm9="G Bb A D",low="D A",Eb="Eb G Bb")
pc=lambda n:(NAME[n[0]]+n.count("#")-n[1:].count("b"))%12
PAN=dict(vn=-.35,vnpz=-.3,vnsp=-.35,vntr=-.35,va=.1,vasp=.1,vc=.3,vcpz=.28,vcsp=.28,vctr=.3,cb=.4,cbpz=.4,solo=-.12,pn=-.05,harp=-.45,hn=.35)
VOL=dict(vc=.075,va=.06,vn=.05,cb=.075,solo=.085,harp=.10,vcpz=.10,cbpz=.12,vnpz=.055,vcsp=.075,vasp=.06,vnsp=.05,vctr=.045,vntr=.030,pn=.10,hn=.055)
CACHE={}
class Score:
    def __init__(s,dur): s.n=int(dur*SR); s.dry=np.zeros((s.n+SR*10,2),np.float32); s.wet=np.zeros_like(s.dry); s.prev=None; s.log=[]
    def put(s,t,y,send=.5):
        i=max(0,int(t*SR)); y=y[:len(s.dry)-i]; s.dry[i:i+len(y)]+=y; s.wet[i:i+len(y)]+=y*send
    def note(s,inst,m,t,d,v=.5,att=None,rel=None,send=None):
        L=B[inst]; near=min(abs(x["m"]-m) for x in L); C=sorted([x for x in L if abs(x["m"]-m)<near+.4],key=lambda x:x["r"]); x=C[min(len(C)-1,int(v*len(C)*.999))] if len(C)<3 else C[int(np.clip(v*len(C)+rng.uniform(-.6,.6),0,len(C)-1))]
        sus=inst in("vc","va","vn","cb","solo","vctr","vntr","hn"); att=att if att is not None else(.16 if sus else .002); rel=rel if rel is not None else(.45 if sus else .5 if inst=="pn" else .25)
        need=d+rel; key=(id(x),round(m,2))
        if key not in CACHE:
            r=2**((m-x["m"])/12); q=np.arange(int(len(x["x"])/r)-2)*r; CACHE[key]=np.stack([map_coordinates(x["x"][:,c],[q],order=2,prefilter=False) for c in(0,1)],1).astype(np.float32); f0=440*2**((m-69)/12); CACHE[key]=sosfilt(butter(2,max(28,f0*.72),'highpass',fs=SR,output='sos'),CACHE[key],axis=0).astype(np.float32)
        y=CACHE[key]; n=int(need*SR)
        if sus and len(y)<n:                       # long note: overlap the sustained middle
            z=y; f=SR; mid=y[int(1.2*SR):]
            while len(z)<n: w=np.linspace(0,1,f)[:,None]**.5; z=np.vstack([z[:-f],z[-f:]*w[::-1]+mid[:f]*w,mid[f:]])
            y=z
        y=y[:n].copy(); k=len(y); e=np.ones(k); a=max(1,int(att*SR)); e[:a]=np.sin(np.linspace(0,np.pi/2,a)[:k]) if k>=a else 1; rr=min(k,int(rel*SR)); e[-rr:]*=np.cos(np.linspace(0,np.pi/2,rr))
        p=PAN.get(inst,0); y*=(e*VOL[inst]*(.35+.9*v))[:,None]*np.array([np.sqrt(1-p),np.sqrt(1+p)],np.float32); y=y.astype(np.float32)
        s.put(t-(.07 if sus else 0)+(rng.uniform(0,.010)),y,send if send is not None else dict(solo=.75,harp=.7,pn=.55,cb=.3,cbpz=.35).get(inst,.6)); s.log.append((round(t,2),inst,round(m)))
    def voices(s,c,n=4,lo=48,hi=70):
        P=[pc(x) for x in CH[c].split()]; T=[m for m in range(lo,hi+1) if m%12 in P]; best=None
        for v in itertools.combinations(T,n):
            if min(b-a for a,b in zip(v,v[1:]))<3 or len({x%12 for x in v})<min(len(P),n): continue
            c_=sum(abs(a-b) for a,b in zip(v,s.prev)) if s.prev else abs(np.mean(v)-59)*3
            c_+=.25*abs(np.mean(v)-59)
            if best is None or c_<best[0]: best=(c_,v)
        s.prev=best[1]; return best[1]
    def bass(s,c,lo=33): r=pc(CH[c].split()[0]); return next(m for m in range(lo,lo+12) if m%12==r)
    def cue(s,a,e,prog,lay,v0=.4,v1=None,tail=.3,stop=None):
        """one line of narration: the chords change on beats of the picture grid"""
        v1=v0 if v1 is None else v1; prog=prog.split(); e2=stop if stop else e; nb=round((e2-a)/BT); cut=[a+BT*round(nb*k/len(prog)) for k in range(len(prog))]+[e2]; sh=stop is not None
        for c,x,y in zip(prog,cut,cut[1:]):
            d=y-x; 
            if d<.2: continue
            V=s.voices(c); bs=s.bass(c); vel=lambda q:v0+(v1-v0)*np.clip((q-a)/(e2-a),0,1); v=vel(x+d*.5); t2=(.05 if sh and y==e2 else tail)
            up=[m+12 for m in V]
            if "s" in lay:
                for m,i in zip(V,("vc","vc" if V[1]<55 else "va","va","va" if V[3]<62 else "vn")): s.note(i,m,x,d+t2,v,att=.35,rel=.7)
            if "h" in lay:
                for m in up[-2:]: s.note("vn",m,x,d+t2,v,att=.4,rel=.7)
            if "c" in lay: s.note("vc",bs+12 if bs<36 else bs,x,d+t2,v,att=.3,rel=.8)
            if "b" in lay: s.note("cb",bs,x,d+t2,v,att=.25,rel=.8)
            if "n" in lay: s.note("hn",bs+12,x,d+t2,v,att=.2,rel=.6); s.note("hn",V[1] if V[1]<62 else V[1]-12,x,d+t2,v*.8,att=.3,rel=.6)
            if "x" in lay:
                for m in (V[2]+12,V[3]+12): s.note("vntr",m,x,d+t2,v*.8,att=.6,rel=.5)
            if "y" in lay: s.note("vctr",bs+12,x,d+t2,v,att=.4,rel=.5)
            if "t" in lay: s.note("pn",bs,x,min(5,d+1.2),v*.8,rel=1); s.note("pn",bs+12,x,min(5,d+1.2),v*.6,rel=1)
            N=round(d/BT)
            tones=[V[0],V[1],V[2],V[3]]; ar=[0,2,1,3,2,1,3,2]
            if "p" in lay:
                for k in range(N): s.note("pn",(up if k%4 else V)[ar[k%8]],x+k*BT,1.6,vel(x+k*BT)*(.75 if k%2 else .9),rel=.9)
            if "q" in lay:
                for k in range(2*N): s.note("pn",up[ar[k%8]],x+k*BT/2,1.2,vel(x+k*BT/2)*(.8 if k%4==0 else .55),rel=.8)
            if "r" in lay:
                H=[bs+12,V[0],V[1],V[2],V[3],up[0],up[1],up[2]]
                for k in range(2*N): s.note("harp",H[[0,2,3,4,5,4,3,2][k%8]],x+k*BT/2,1.6,vel(x+k*BT/2)*(.8 if k%4==0 else .55),rel=.6)
            if "z" in lay:
                for k in range(N):
                    s.note("cbpz",[bs,bs+12,bs,V[0] if V[0]<56 else V[0]-12][k%4],x+k*BT,.55,vel(x+k*BT)*(.95 if k%4==0 else .6))
                    if k%2: s.note("vcpz",V[1],x+k*BT,.5,vel(x)*.55); s.note("vcpz",V[2],x+k*BT+BT/2,.5,vel(x)*.4)
            if "g" in lay:
                for k in range(N): s.note("vnpz",up[[1,3,2,3][k%4]],x+k*BT,.5,vel(x)*.6); s.note("vnpz",up[[2,1,3,0][k%4]],x+(k+.5)*BT,.5,vel(x)*.45)
            if "o" in lay:
                for k in range(2*N): q=x+k*BT/2; s.note("vcsp",[bs+12,V[1],bs+12,V[2]][k%4] if bs+12>=36 else V[0],q,.26,vel(q)*(.95 if k%4==0 else .55))
            if "O" in lay:
                for k in range(4*N): q=x+k*BT/4; s.note("vasp",[V[2],V[1],V[3],V[1]][k%4],q,.2,vel(q)*(.95 if k%4==0 else .5)); (k%2==0) and s.note("vnsp",up[[1,2][k//2%2]],q,.2,vel(q)*.6)
            if "e" in lay:
                f0=440*2**((bs-69)/12)*(2 if bs<40 else 1)
                for k in range(int(round(d/(BT/4)))):
                    q=x+k*BT/4; st_=[0,0,12,0,0,0,1,0,0,0,12,0,3,0,1,0][k%16]; ac=[1,.4,.6,.4,.85,.35,.7,.35][k%8]; L_=np.arange(int(.15*SR))/SR; fr=f0*2**(st_/12); w=2*((fr*L_)%1)-1+.7*np.sign(np.sin(2*np.pi*fr*1.004*L_)); w=sosfilt(butter(2,500+1500*float(vel(q)),"lowpass",fs=SR,output="sos"),w)*np.exp(-L_*22)*np.minimum(1,L_*600); s.put(q,np.stack([w,w],1).astype(np.float32)*float(.055*ac*(.4+vel(q))),.25)
                    if k%2==0: L2=np.arange(int(.05*SR))/SR; c_=(np.sin(2*np.pi*(2600 if k%4==0 else 1900)*L2)+.6*rng.standard_normal(len(L2)))*np.exp(-L2*130)*(1 if k%4==0 else .45); s.put(q,np.stack([c_*.8,c_],1).astype(np.float32)*.016,.3)
            if "d" in lay:
                for k in range(N):
                    q=x+k*BT; s.hit(q,.55*vel(q)) if k%2==0 else s.hit(q,.30*vel(q))
                    L_=np.arange(int(.35*SR))/SR; w=(sosfilt(butter(2,[180,5200],"bandpass",fs=SR,output="sos"),rng.standard_normal(len(L_)))*np.exp(-L_*15)+np.sin(2*np.pi*185*L_)*np.exp(-L_*24))*float(.10*vel(q))
                    if k%2: s.put(q,np.stack([w,w],1).astype(np.float32),.5)
            if "k" in lay:
                for k in range(0,N,2): s.hit(x+k*BT,.16*vel(x)); s.hit(x+k*BT+.27,.10*vel(x))
    def mel(s,inst,t,txt,v=.55,oct=0,beat=BT):
        q=t; L=txt.split()
        for w in L:
            n,b=w.split(":"); d=float(b)*beat
            if n!="-": s.note(inst,nm(n)+12*oct,q,d+(.12 if inst in("solo","vc","vn","hn") else .9),v,att=.12 if inst in("solo","vc","vn","hn") else None,rel=.35 if inst in("solo","vc","vn","hn") else .9)
            q+=d
        return q
    def hit(s,t,a=.3): y=B["bd"][0 if a<.2 else 1 if a<.4 else 2][:int(2.5*SR)].copy(); y*=np.linspace(1,0,len(y))[:,None]**.7; s.put(t,y*a*.55,.5)
    def roll(s,t,end,a=.25):
        n=int((end-t)*SR); r=2**((45-ROLLP)/12); q=np.arange(n)*r; x=B["roll"]; q=q%(len(x)-2); y=np.stack([map_coordinates(x[:,c],[q],order=1) for c in(0,1)],1)*np.linspace(0,1,n)[:,None]**1.8; y[-900:]*=np.linspace(1,0,900)[:,None]; s.put(t,(y*a).astype(np.float32),.5)
    def swell(s,end,a=.05):                    # one real cymbal, only where a chapter turns
        x=B["cym"]; p=int(np.abs(x).max(1).argmax()); k=min(p,int(end*SR)); y=x[p-k:p+int(1.5*SR)].copy(); y*=np.interp(np.arange(len(y)),[0,k,len(y)],[.6,1,0])[:,None]; s.put(end-k/SR,y*a,.6)
    def out(s):
        r=np.random.default_rng(5); n=int(2.6*SR); t=np.arange(n)/SR; o=[]
        for c in(0,1):
            h=r.standard_normal(n)*np.exp(-t*2.9)*np.minimum(1,t/.018); h=sosfilt(butter(1,[180,3800],"bandpass",fs=SR,output="sos"),h); h[:int(.014*SR)]=0; h/=np.sqrt((h**2).sum()); o.append(s.dry[:,c]+.85*fftconvolve(s.wet[:,c],h.astype(np.float32))[:len(s.dry)])
        return np.stack(o,1)[:s.n]
ROLLP=41.72
def score(P):
    E=json.load(open(pathlib.Path(__file__).parent.parent/"assets/emotions.json")); S=Score(P["duration"]); Q=P["scenes"]; motif=P.get("motif","")
    MOTIF_INST={"haunting":("solo",1,0.52,1.25),"dread":("vc",-1,0.52,1.3),"sadness":("pn",0,0.48,1.15),"suspense":("pn",0,0.45,1.0),"wonder":("harp",0,0.55,1.0),"triumph":("hn",0,0.65,0.9),"confrontation":("hn",0,0.62,0.85),"announcement":("solo",0,0.60,1.0)}
    for i,c in enumerate(Q):
        m=dict(E[c["emotion"]]["music"]); m.update(c.get("music") or {}); a,b=c["start"],c["end"]; nx=Q[i+1] if i+1<len(Q) else None
        if m.get("silence") or not m["layers"]: continue
        cut=nx is None or (nx.get("music") or {}).get("silence") or nx["emotion"]=="shock"
        n=max(1,round((b-a)/2.5)); pr=m["prog"].split(); pr=" ".join((pr*(n//len(pr)+1))[:n]); S.cue(a,b,pr,m["layers"],*m["dyn"],stop=b-.05 if cut else None)
        if m.get("melody"): S.mel(m["melody"][0],a+m["melody"][2],m["melody"][1],.6)
        elif motif and c["emotion"] in MOTIF_INST and (b-a)>=3.5 and (i==0 or c["emotion"]!=Q[i-1]["emotion"]):
            inst,oct_,mv,sp=MOTIF_INST[c["emotion"]]; S.mel(inst,a+.35,motif,mv,oct_,BT*sp)
        for h in m.get("hits",[]): S.hit(h,.42)
        if nx and E[nx["emotion"]]["music"]["dyn"][1]-m["dyn"][1]>.2 and b-a>2.5:
            S.roll(b-1.6,b-.06,.18)
            if nx["emotion"] in("confrontation","thrill","triumph"): S.swell(b-.04,.045)
    y=S.out(); t=np.arange(len(y))/SR; y*=np.interp(t,[0,.3,P["duration"]-1.4,P["duration"]-.05],[0,1,1,0])[:,None]
    for i,c in enumerate(Q):                                    # true silence is written, not left to chance
        if (c.get("music") or {}).get("silence") or c["emotion"]=="shock": y*=np.interp(t,[c["start"]-.03,c["start"]+.12,c["end"]-.02,c["end"]+.02],[1,0,0,1])[:,None]
    return y/max(1e-6,np.abs(y).max())*.8
if __name__=="__main__":
    import soundfile as sf; P=json.load(open(sys.argv[1])); y=score(P); sf.write(sys.argv[2],y.astype(np.float32),SR); print(sys.argv[2],"%.1fs"%(len(y)/SR))
