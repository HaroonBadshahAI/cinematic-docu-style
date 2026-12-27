#!/usr/bin/env python3
"""voice.py PLAN.json MODEL_DIR OUT_DIR   -> OUT_DIR/voice.wav (48 kHz, film length) and OUT_DIR/lines.json
MODEL_DIR holds kokoro-v1.0.onnx and voices-v1.0.bin. Every line is spoken with its scene's emotion (assets/emotions.json);
a line may override it: {"at":3.2,"text":"...","emotion":"sadness","speed":.8,"shift":-1,"range":1,"tail":-2}. If a line does not fit, CUT WORDS: it is never rushed above 8 percent."""
import sys,json,os,pathlib,numpy as np,soundfile as sf,parselmouth
from parselmouth.praat import call
from kokoro_onnx import Kokoro
from scipy.signal import butter,sosfilt,resample_poly; from scipy.ndimage import uniform_filter1d
plan,md,out=sys.argv[1:4]; os.makedirs(out,exist_ok=True); P=json.load(open(plan)); E=json.load(open(pathlib.Path(__file__).parent.parent/"assets/emotions.json")); SR=48000
k=Kokoro(os.path.join(md,"kokoro-v1.0.onnx"),os.path.join(md,"voices-v1.0.bin")); V=k.get_voice_style
VOICE={
    "story":V("am_onyx")*.55+V("am_fenrir")*.2+V("am_michael")*.25,
    "urgent":V("am_onyx")*.3+V("am_fenrir")*.5+V("am_michael")*.2,
    "woman":V("af_heart")*.55+V("af_bella")*.45,
    "witness":V("am_michael")*.65+V("am_echo")*.35,
}
def direct(y,sr,shift,rng,tail):
    s=parselmouth.Sound(np.pad(y.astype(np.float64),(int(.05*sr),)*2),sr); m=call(s,"To Manipulation",0.01,55,300); pt=call(m,"Extract pitch tier"); n=call(pt,"Get number of points")
    if n<3: return y
    pts=[(call(pt,"Get time from index",i),call(pt,"Get value at index",i)) for i in range(1,n+1)]; med=np.median([f for _,f in pts]); a,b=pts[0][0],pts[-1][0]; call(pt,"Remove points between",0,s.duration)
    for x,f in pts: call(pt,"Add point",x,float(med*(f/med)**rng*2**((shift+tail*max(0,((x-a)/max(b-a,1e-3)-.62)/.38))/12)))
    call([pt,m],"Replace pitch tier"); return call(m,"Get resynthesis (overlap-add)").values[0]
def phrase(text,voice,speed,shift,rng,tail):
    # Support dramatic internal pauses on " — " or "..."
    import re
    parts=[p.strip() for p in re.split(r"\s+—\s+|\.\.\.",text) if p.strip()]
    segs=[]; sr=24000
    for idx,pt in enumerate(parts):
        a,sr=k.create(pt,voice=VOICE.get(voice,VOICE["story"]),speed=speed,lang="en-us")
        y=direct(a,sr,shift,rng,tail if idx==len(parts)-1 else tail*0.25)
        nz=np.flatnonzero(np.abs(y)>.012*max(1e-6,np.abs(y).max())/.9)
        if len(nz): y=y[max(0,nz[0]-int(.02*sr)):nz[-1]+int(.10*sr)]
        f=min(len(y)//2,int(.008*sr))
        if f>1: y[:f]*=np.linspace(0,1,f); y[-f:]*=np.linspace(1,0,f)
        segs.append(y)
        if idx<len(parts)-1: segs.append(np.zeros(int(.34*sr),np.float32))
    return np.concatenate(segs) if segs else np.zeros(int(.1*sr),np.float32),sr
def tone(y):                                             # warm broadcast tone + gentle 6-9 kHz de-esser + presence
    f=lambda x,t,w:sosfilt(butter(2,w,t,fs=SR,output="sos"),x)
    y=f(y,"highpass",72)
    sib=f(y,"bandpass",[6000,9200]); se=np.sqrt(np.maximum(uniform_filter1d(sib*sib,400),1e-8))
    y=y-sib*np.clip((se-.035)/.06,0,.45)                 # tame harsh sibilance
    y=y+f(y,"lowpass",180)*.32+f(y,"bandpass",[2400,5200])*.45
    e=np.sqrt(np.maximum(uniform_filter1d(y*y,1500),1e-7))
    return y*np.minimum(4,.12/np.maximum(e,.02))**.45
if __name__=="__main__":
    T=np.zeros(int(P["duration"]*SR)); L=[]; bad=0
    items=[(l,s) for s in P["scenes"] for l in s.get("voice",[])]
    for i,(l,s) in enumerate(items):
        em=l.get("emotion",s["emotion"]); q=E[em]["voice"]; spk=l.get("speaker",q[0]); at=l.get("at",s["start"]+q[6]*.5); nxt=items[i+1][0].get("at",items[i+1][1]["start"]) if i+1<len(items) else P["duration"]; room=nxt-.25-at
        sp=l.get("speed",q[1]); a=(l.get("shift",q[2]),l.get("range",q[3]),l.get("tail",q[4])); y,sr=phrase(l["text"],spk,sp,*a); d=len(y)/sr
        if d>room: sp=min(sp*1.08,sp*d/room*1.01); y,sr=phrase(l["text"],spk,sp,*a); d=len(y)/sr
        flag="" if d<=room+.02 else "   <-- TOO LONG by %.2fs: cut words"%(d-room); bad+=bool(flag); y=tone(resample_poly(y,SR,sr)); j=int(at*SR); y=y[:len(T)-j]; T[j:j+len(y)]+=y; L.append(dict(start=round(at,3),end=round(at+d,3),emotion=em,text=l["text"])); print("%6.2f-%6.2f %-13s x%.2f %s%s"%(at,at+d,em,sp,l["text"],flag))
    sf.write(out+"/voice.wav",(T/max(1e-6,np.abs(T).max())*.9).astype(np.float32),SR); json.dump(L,open(out+"/lines.json","w"),indent=1); sys.exit(1 if bad else 0)
