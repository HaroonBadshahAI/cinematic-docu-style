#!/usr/bin/env python3
"""orchestra_bank.py VSCO_DIR bank.pkl   - once per machine.
VSCO 2 Community Edition: a real recorded orchestra, CC0 (free for any use): https://github.com/sgossner/VSCO-2-CE
  git clone --filter=blob:none --no-checkout --depth 1 https://github.com/sgossner/VSCO-2-CE vsco && cd vsco
  git sparse-checkout set --no-cone "/Strings/Cello Section/" "/Strings/Violin Section/" "/Strings/Viola Section/" "/Strings/Solo Violin/" "/Strings/Harp/" "/Strings/Solo Contrabass/" "/Keys/Upright Nr1/" "/Brass/F Horn/sus/" "/Percussion/" && git checkout
Sample names use mixed octave conventions, so the true pitch of every sample is measured here; wrong ones are dropped."""
import sys,glob,re,os,numpy as np,soundfile as sf,pickle
from scipy.signal import resample_poly
R=sys.argv[1].rstrip("/")+"/"; OUT=sys.argv[2]; SR=48000
SETS=dict(vc="Strings/Cello Section/susvib",va="Strings/Viola Section/susvib",vn="Strings/Violin Section/susVib",cb="Strings/Solo Contrabass/SusVib",solo="Strings/Solo Violin/Arco Vib",harp="Strings/Harp",vcpz="Strings/Cello Section/pizzT",cbpz="Strings/Solo Contrabass/Pizz",vnpz="Strings/Violin Section/Pizz",vcsp="Strings/Cello Section/spic",vasp="Strings/Viola Section/spic",vnsp="Strings/Violin Section/Spic",vctr="Strings/Cello Section/trem",vntr="Strings/Violin Section/Trem",pn="Keys/Upright Nr1",hn="Brass/F Horn/sus",timp="Percussion/Timpani")
NN=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def pitch(x,pc,lo,hi):
    """octave from the sound itself: harmonic sum at each octave of the named note"""
    n=min(len(x),SR); s=np.abs(np.fft.rfft(x[:n]*np.hanning(n),4*SR)); f=lambda h:h*4
    best=None
    for m in range(lo,hi+1):
        if m%12!=pc: continue
        for c in np.arange(-60,61,4):
            fr=440*2**((m-69+c/100)/12); a=sum(s[int(f(fr*h))-1:int(f(fr*h))+2].max()/h**.6 for h in range(1,9) if fr*h<9000); o=sum(s[int(f(fr*(h+.5)))-1:int(f(fr*(h+.5)))+2].max()/(h+.5)**.6 for h in range(0,8) if fr*(h+.5)<9000)
            v=a-1.0*o
            if best is None or v>best[0]: best=(v,m,c)
    return best[1],best[2]
RNG=dict(vc=(36,79),va=(48,86),vn=(55,98),cb=(26,62),solo=(55,102),harp=(23,104),vcpz=(36,76),cbpz=(26,62),vnpz=(55,96),vcsp=(36,79),vasp=(48,86),vnsp=(55,98),vctr=(36,79),vntr=(55,98),pn=(23,108),hn=(33,79),timp=(36,60))
B={}
for k,d in SETS.items():
    L=[]
    for p in sorted(glob.glob(R+d+"/*.wav")):
        n=os.path.basename(p); m=re.search(r"_([A-G])(#?)(-?\d)_",n) or re.search(r"([A-G])(#?)(\d)",n)
        if not m: continue
        x,sr=sf.read(p,always_2d=True); x=resample_poly(x[:sr*(9 if k in("vc","va","vn","cb","solo","vctr","vntr","hn") else 6)],160,147,axis=0) if sr==44100 else x[:SR*9]
        if x.shape[1]==1: x=np.repeat(x,2,1)
        e=np.abs(x).max(1); i=int(np.argmax(e>.04*e.max())); x=x[max(0,i-240):]
        mono=x.mean(1); seg=mono[int(.05*SR):]; pc=(NN[m[1]]+bool(m[2]))%12; midi,c=pitch(seg,pc,*RNG[k])
        r=np.sqrt((mono[:SR]**2).mean()+1e-12); L.append(dict(m=midi+c/100,named=m[1]+m[2]+m[3],r=r,file=n,x=(x/r).astype(np.float32)))
    B[k]=L; print(k,len(L))
from collections import Counter
for k,L in B.items():
    if not L: continue
    off=lambda s:round(s["m"])-(12*int(re.search(r"-?\d",s["named"])[0])+NN[s["named"][0]]+("#" in s["named"]))
    c=Counter(map(off,L)).most_common(1)[0][0]; n=len(L); B[k]=[s for s in L if off(s)==c and abs(s["m"]-round(s["m"]))<.45]; print(k,n,"->",len(B[k]))
B["timp"]=[]
def raw(p):
    x,sr=sf.read(R+p,always_2d=True); x=x[:sr*8]; x=resample_poly(x,160,147,axis=0) if sr==44100 else x; x=np.repeat(x,2,1) if x.shape[1]==1 else x
    e=np.abs(x).max(1); x=x[max(0,int(np.argmax(e>.04*e.max()))-100):]; return (x/np.abs(x).max()).astype(np.float32)
B["bd"]=[raw(f"Percussion/BDrumNewhit_v{v}_rr1_Sum.wav") for v in (2,4,6)]
B["roll"]=raw("Percussion/Timpani/Rolls/Timpani1_Roll_v3_rr1_Sum.wav"); B["cym"]=raw("Percussion/susCymb1-cresc-Long_v1.wav")
s_=B["roll"][24000:120000].mean(1); f=np.abs(np.fft.rfft(s_*np.hanning(len(s_)))); fr=np.fft.rfftfreq(len(s_),1/SR); w=(fr>55)&(fr<220); print("roll pitch",fr[w][f[w].argmax()],"cym peak at",np.abs(B["cym"]).max(1).argmax()/SR)
pickle.dump(B,open(OUT,"wb"))
