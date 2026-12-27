#!/usr/bin/env python3
"""mix.py DIR   (DIR has voice.wav, lines.json, music.wav, optional sfx.wav; all 48 kHz and film length)
Writes mix.wav plus the processed stems voice_out.wav, music_out.wav, sfx_out.wav for verify.py.
Law of this mix: while the narrator speaks, the music is 10-15 LU below him (by emotion); when he is silent it may rise, even above him."""
import sys,json,pathlib,subprocess,re,numpy as np,soundfile as sf; sys.path.insert(0,str(pathlib.Path(__file__).parent)); from loud import *
from scipy.ndimage import gaussian_filter1d,maximum_filter1d; from scipy.signal import butter,sosfilt,fftconvolve
D=pathlib.Path(sys.argv[1]); SR=48000; E=json.load(open(pathlib.Path(__file__).parent.parent/"assets/emotions.json")); L=json.load(open(D/"lines.json")); rd=lambda q:np.nan_to_num(sf.read(D/q)[0])
V=rd("voice.wav"); V=V.mean(1) if V.ndim>1 else V; n=len(V); N=n//480; REF=-18.
st=lambda x:(lambda y:np.vstack([y[:n],np.zeros((max(0,n-len(y)),2))]))(np.stack([x,x],1) if x.ndim==1 else x)
M=st(rd("music.wav")); X=st(rd("sfx.wav")) if (D/"sfx.wav").exists() else np.zeros((n,2))
O=np.zeros(n)
for l in L:                                              # each line at the same loudness, plus the gain its emotion asks for (never more than 2 dB)
    a,b=int(l["start"]*SR),min(n,int(l["end"]*SR)+int(.05*SR)); s=V[a:b]; O[a:b]+=s*10**((REF+max(-2,min(2,E[l["emotion"]]["voice"][5]))-lufs(s))/20)
V=O; talk=np.zeros(N); und=np.full(N,12.); gap=np.full(N,4.); mid=[(l["start"]+l["end"])/2 for l in L]
for i in range(N):
    e=E[L[int(np.argmin([abs(i/100-m) for m in mid]))]["emotion"]]["music"] if L else dict(under=12,gap=2); und[i],gap[i]=max(10,e["under"]),e["gap"]
for l in L: talk[max(0,int((l["start"]-.10)*100)):int((l["end"]+.08)*100)]=1
duck=gaussian_filter1d(maximum_filter1d(talk,20),16)     # goes down before the first word, comes back in about half a second
def ride(x,under,gap_,win,follow,up,fast_cap):
    slow=curve(x,1.6); alive=slow>-52; tgt=REF-(under*duck+gap_*(1-duck)); g=np.where(alive,np.clip((tgt-slow)*follow,-40,up),0.)
    f=curve(x,win); lim=np.where(talk>0,REF-under+fast_cap,REF-gap_+5); g=np.minimum(g,lim-f); g=-maximum_filter1d(-g,9); g=gaussian_filter1d(g,9); return x*(10**(np.interp(np.arange(n)/480,np.arange(N)+.5,g)/20))[:,None]
M=ride(M,und,gap,.4,.8,14,1.0); f=lambda x,t,w:sosfilt(butter(2,w,t,fs=SR,output="sos"),x,axis=0); dn=np.interp(np.arange(n)/480,np.arange(N)+.5,duck)[:,None]
M=M-f(M,"bandpass",[1300,3600])*.30*dn                   # leave the consonants to the voice
if np.abs(X).max()>0: X=ride(X,np.full(N,12.),np.full(N,1.),.1,0.,0,0.)
r=np.random.default_rng(1); k=int(1.5*SR); ir=r.standard_normal((k,2))*np.exp(-np.arange(k)/SR*4)[:,None]; ir=f(ir,"bandpass",[300,4000]); ir/=np.sqrt((ir**2).sum(0)); wet=np.stack([fftconvolve(V,ir[:,c])[:n] for c in(0,1)],1)*.08
for _ in range(4):                                       # measure, and turn the music down again if any line still breaks the law
    worst=0
    for l in L:
        a,b=int(l["start"]*SR),int(l["end"]*SR); d=lufs(V[a:b])-lufs(M[a:b]); need=10.3-d
        if need>0: worst=max(worst,need); env=np.zeros(N); env[max(0,int(l["start"]*100)-12):int(l["end"]*100)+10]=-need-.3; M*=(10**(np.interp(np.arange(n)/480,np.arange(N)+.5,gaussian_filter1d(env,7))/20))[:,None]
    if worst<=0: break
out=V[:,None]+wet+M+X; sf.write(D/"_m.wav",(out/np.abs(out).max()*.9).astype(np.float32),SR); sc=.9/np.abs(out).max()
sh=lambda c:subprocess.run(c,capture_output=True,text=True).stderr; I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",sh(["ffmpeg","-hide_banner","-nostats","-i",str(D/"_m.wav"),"-af","ebur128=framelog=quiet","-f","null","-"]))[-1]); g=-14-I
sh(["ffmpeg","-loglevel","error","-y","-i",str(D/"_m.wav"),"-af",f"highpass=f=28,volume={g}dB,aresample=192000,alimiter=limit=0.84:attack=4:release=80:level=false,aresample=48000",str(D/"mix.wav")]); (D/"_m.wav").unlink()
for q,x in(("voice_out",np.stack([V,V],1)),("music_out",M),("sfx_out",X)): sf.write(D/f"{q}.wav",(x*sc*10**(g/20)).astype(np.float32),SR,subtype="FLOAT")
print("mixed to -14 LUFS"); print("\n".join("%6.2f %-13s voice above music %.1f LU"%(l["start"],l["emotion"],lufs(V[int(l["start"]*SR):int(l["end"]*SR)])-lufs(M[int(l["start"]*SR):int(l["end"]*SR)])) for l in L))
