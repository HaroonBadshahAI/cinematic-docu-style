#!/usr/bin/env python3
"""verify.py pre  PLAN.json                       before anything is rendered
verify.py post PLAN.json VIDEO.mp4 MIX_DIR [ASR_DIR]   before anything is sent (MIX_DIR from mix.py; ASR_DIR = sherpa-onnx whisper base.en, optional)
Exit code 1 = do not go on / do not deliver. Also writes contact.jpg next to the video: LOOK at it."""
import sys,json,pathlib,subprocess,re; H=pathlib.Path(__file__).parent; sys.path.insert(0,str(H)); E=json.load(open(H.parent/"assets/emotions.json")); bad=[];warn=[];ok=[]
def T(c,good,fail,hard=True): (ok if c else bad if hard else warn).append(good if c else fail)
mode=sys.argv[1]; P=json.load(open(sys.argv[2])); Q=P["scenes"]; D=P["duration"]; NEED="id start end emotion new_info action size angle move transition_in light palette sfx".split()
if mode=="pre":
    for c in Q:
        miss=[k for k in NEED if c.get(k) in(None,"",[])]; T(not miss,f"{c.get('id')}: complete",f"{c.get('id')}: missing {', '.join(miss)}"); T(c.get("emotion") in E,f"{c.get('id')}: emotion known",f"{c.get('id')}: emotion must be one of {', '.join(k for k in E if k[0]!='_')}")
    T(abs(Q[0]["start"])<.01 and abs(Q[-1]["end"]-D)<.05 and all(abs(a["end"]-b["start"])<.01 for a,b in zip(Q,Q[1:])),"scenes join without gaps","scenes overlap or leave a gap, or do not cover the whole film")
    L=[(l,c) for c in Q for l in c.get("voice",[])]; T(len(L)>0,f"narration: {len(L)} lines","NO VOICEOVER in the plan")
    g=0; p=0
    for c in Q:
        if c.get("voice"): T(c["start"]-p<=(9 if P["style"]=="chapter" else 6) or c.get("silent_on_purpose"),"","more than %ds without narration before %s: add a line, or set silent_on_purpose with the reason"%(9 if P["style"]=="chapter" else 6,c["id"])); p=c["end"]
    T(any((E[c["emotion"]]["music"]["layers"] or (c.get("music") or {}).get("layers")) for c in Q if c["emotion"] in E),"music planned","NO MUSIC in the plan")
    for l,c in L:
        e=l.get("emotion",c["emotion"]); T(e==c["emotion"] or c.get("contrast"),"",f"{c['id']}: the voice is '{e}' but the scene is '{c['emotion']}'. Match them, or write the reason in 'contrast'"); w=len(l["text"].split()); T(w<=22,"",f"{c['id']}: line of {w} words, split it",False)
        if P.get("factual"): T(bool(c.get("source")) or c.get("opinion"),"",f"{c['id']}: no source for this line")
    for c in Q:
        k=c.get("keyword"); 
        if k: T(len(k.split())<=3,"",f"{c['id']}: keyword '{k}' is a sentence, use 1-3 words"); said=re.sub(r"[^a-z0-9]","",(" ".join(l["text"] for l in c.get("voice",[]))).lower()); T(all(re.sub(r"[^a-z0-9]","",w.lower()) in said for w in c.get("keyword_says",k).split()),"",f"{c['id']}: keyword '{k}' is not what he says (put the spoken form in keyword_says)",False); T(bool(c.get("keyword_place")),"",f"{c['id']}: say where '{k}' stands in the scene (behind the towers, on the wall...), never just 'centre'")
    for a,b in zip(Q,Q[1:]): T((a["size"],a["angle"],a["move"])!=(b["size"],b["angle"],b["move"]),"",f"{a['id']} -> {b['id']}: same size, angle and move twice"); T(a["new_info"]!=b["new_info"],"",f"{b['id']} tells nothing new")
    n=[c["end"]-c["start"] for c in Q]; m=sum(n)/len(n)
    if P["style"]=="chapter": T(2.4<=m<=8,f"average shot {m:.1f}s suits a chapter",f"average shot {m:.1f}s: a chapter breathes, 3-6s"); T(any(c["emotion"] in("calm","tender","sadness","question","shock") for c in Q),"has a rest","no quiet scene: a chapter needs one place to breathe"); T(bool(P.get("question")),"chapter question set","write the ONE question this chapter answers (question)"); T(bool(P.get("next_hint")),"ends on a hook","no hook to the next chapter (next_hint)")
    else: T(.8<=m<=3.2,f"average shot {m:.1f}s suits a trailer",f"average shot {m:.1f}s for a trailer",False)
    T(any((c.get("music") or {}).get("silence") or c["emotion"]=="shock" for c in Q),"one real silence planned","no silence planned before the biggest moment",False)
    act_words=("walk","run","jump","type","typing","punch","kick","fight","dance","dancing","hold","phone","look","sit","stand","sneak","climb")
    char_scenes=[c["id"] for c in Q if any(w in c.get("action","").lower() for w in act_words) and not c.get("char_shot") and not c.get("silhouette_only")]
    if char_scenes: warn.append(f"scenes with human motion without char_shot (VRM+mocap) declared: {', '.join(char_scenes[:6])} — use render_characters.py + painter.person() for natural continuous movement")
    if P.get("mode_3d"): ok.append("optional stylized 3D mode enabled")
else:
    import numpy as np,soundfile as sf,cv2; from loud import *; V=sys.argv[3]; M=pathlib.Path(sys.argv[4]); pr=json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",V],capture_output=True,text=True).stdout); ty={s["codec_type"]:s for s in pr["streams"]}
    T("video" in ty,"picture","no picture"); T("audio" in ty,"sound track","NO SOUND in the file"); d=float(pr["format"]["duration"]); T(abs(d-D)<.3,f"length {d:.2f}s",f"length {d:.2f}s, planned {D}s")
    if bad: print("FAIL"); [print("  FAIL ",b) for b in bad]; sys.exit(1)
    e=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",V,"-af","ebur128=peak=true:framelog=quiet","-f","null","-"],capture_output=True,text=True).stderr; I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",e)[-1]); K=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",e)[-1]); T(-16<=I<=-12.5,f"loudness {I} LUFS",f"loudness {I} LUFS, wanted -14"); T(K<=-.9,f"peak {K} dBFS",f"peak {K} dBFS: clipping")
    L=json.load(open(M/"lines.json")); v,mu,x=(sf.read(M/f"{q}_out.wav")[0] for q in("voice","music","sfx")); SR=48000; T(all(np.isfinite(q).all() for q in(v,mu,x)),"sound is clean","broken samples in the sound"); T(len(L)>0,f"{len(L)} spoken lines","NO VOICEOVER"); T(float(np.abs(x).max())>0.005,"sound effects present","NO AUDIBLE SFX in sfx_out.wav"); [T(b["start"]-a["end"]>=.08,"",f"{a['start']:.1f}s he runs into his own next line: cut words from '{a['text'][:40]}'") for a,b in zip(L,L[1:])]
    for l in L:
        a,b=int(l["start"]*SR),int(l["end"]*SR); q=lufs(v[a:b])-lufs(mu[a:b]); T(q>=10,"",f"{l['start']:.1f}s music is only {q:.1f} LU under the voice (needs 10+): '{l['text'][:40]}'"); T(q<=22 or l["emotion"] in("shock","question"),"",f"{l['start']:.1f}s music has almost vanished ({q:.0f} LU under)",False); T(lufs(v[a:b])-lufs(x[a:b])>=6,"",f"{l['start']:.1f}s a sound effect covers the voice")
    g=np.ones(len(v),bool)
    for l in L: g[int((l["start"]-.3)*SR):int((l["end"]+.3)*SR)]=0
    q=[lufs(mu[int(c["start"]*SR):int(c["end"]*SR)]) for c in Q if c["emotion"]!="shock" and not (c.get("music") or {}).get("silence")]; T(min(q)>-48,"music in every scene that wants it","a scene has no audible music"); T(g.sum()==0 or lufs(mu,g)>lufs(mu,~g)+1.5,"music rises when he stops","music does not rise in the pauses",False)
    if len(sys.argv)>5:
        import sherpa_onnx,difflib; from scipy.signal import resample_poly; p=sys.argv[5].rstrip("/")+"/base.en-"; R=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=p+"encoder.int8.onnx",decoder=p+"decoder.int8.onnx",tokens=p+"tokens.txt",num_threads=2); subprocess.run(["ffmpeg","-loglevel","error","-y","-i",V,"-ac","1","-ar","16000",str(M/"_a.wav")]); y=sf.read(M/"_a.wav")[0]; w=lambda s:re.sub(r"[^a-z ]","",s.lower().replace("-"," ")).split()
        for l in L: s=R.create_stream(); s.accept_waveform(16000,y[int(max(0,l["start"]-.12)*16000):int((l["end"]+.2)*16000)].astype(np.float32)); R.decode_stream(s); r=difflib.SequenceMatcher(None,w(l["text"]),w(s.result.text)).ratio(); T(r>=.7,"",f"{l['start']:.1f}s hard to understand ({r:.2f}): said '{l['text']}', heard '{s.result.text.strip()}'")
        ok.append("every line understood in the final mix")
    c=cv2.VideoCapture(V); fps=c.get(5); n=int(c.get(7)); pv=None; still=0; blk=0; S=[]; bigstill=0; step=max(1,n//40)
    for i in range(n):
        r,f=c.read()
        if not r: break
        s_=cv2.resize(f,(160,90),interpolation=cv2.INTER_AREA); g_=s_.astype(np.int16)
        if i%step==0 and len(S)<40: S.append(cv2.resize(f,(384,216)))
        if g_[12:78].mean()<2.5: blk+=1
        elif pv is not None: still=still+1 if np.abs(g_-pv).mean()<.18 else 0; bigstill=max(bigstill,still)
        pv=g_
    T(n>0 and abs(n/fps-D)<.3,f"{n} frames decode","video does not decode to the end"); T(bigstill/fps<1.6,"nothing stands frozen",f"a frozen picture for {bigstill/fps:.1f}s"); T(blk/fps<max(3,.12*D),f"black {blk/fps:.1f}s",f"{blk/fps:.1f}s of black",False)
    while len(S)%8: S.append(S[0]*0)
    o=str(pathlib.Path(V).parent/"contact.jpg"); cv2.imwrite(o,np.vstack([np.hstack(S[i:i+8]) for i in range(0,len(S),8)])); ok.append("contact sheet: "+o)
print("PASS" if not bad else "FAIL"); [print("  FAIL ",b) for b in bad]; [print("  look at",b) for b in warn]; print("  ok:","; ".join(dict.fromkeys(o for o in ok if o)))
sys.exit(1 if bad else 0)
