#!/usr/bin/env python3
"""render_characters.py SITE SHOTS.json OUT_DIR [port]
SITE: folder with characters.html, characters.js, node_modules (npm i three @pixiv/three-vrm), your .vrm files and mo/<clip>.json from bvh2vrm.py.
SHOTS.json: {"cast":{"man":"man.vrm"},"clips":["09_01"],"shots":[{"id":"run","frames":30,"speed":1,"who":{"man":{"clip":"09_01"}},"cam":{"fov":24,"on":"hips","pos":[5,-0.1,0.4],"at":[0,0,0]}}]}
Numbers inside who/cam may be [from,to] pairs written as {"k":[a,b]} to move them during the shot (eased). Writes OUT/<id>_<frame>.png and _n.jpg, which painter.person() reads. Runs without a GPU."""
import sys,json,base64,subprocess,time,os
from playwright.sync_api import sync_playwright
_BROWSERS=(
    "/usr/bin/google-chrome","/usr/bin/chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)
site,js,out=sys.argv[1:4]; port=sys.argv[4] if len(sys.argv)>4 else "8131"; J=json.load(open(js)); os.makedirs(out,exist_ok=True); exe=next((p for p in _BROWSERS if p and os.path.exists(p)),None)
def ev(x,u):
    if isinstance(x,dict): return x["k"][0]+(x["k"][1]-x["k"][0])*(u*u*(3-2*u)) if set(x)=={"k"} else {a:ev(b,u) for a,b in x.items()}
    return [ev(a,u) for a in x] if isinstance(x,list) else x
srv=subprocess.Popen([sys.executable,"-m","http.server",port,"--bind","127.0.0.1"],cwd=site,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=exe,args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"]); g=b.new_page(viewport={"width":1920,"height":900}); g.on("pageerror",lambda e:print("page error:",e)); g.goto(f"http://127.0.0.1:{port}/characters.html"); g.wait_for_function("window.ready",timeout=120000); g.evaluate("c=>window.cast(c)",J["cast"]); g.evaluate("c=>window.clips(c)",J.get("clips",[]))
        for s in J["shots"]:
            t0=time.time(); n=s["frames"]
            for i in range(n):
                f=f"{out}/{s['id']}_{i:03d}"; u=i/max(1,n-1); t=s.get("t0",0)+i/24*s.get("speed",1); w=ev(s["who"],u)
                for a in w.values(): a["t"]=a.get("from",0)+i/24*a.get("speed",s.get("speed",1))
                A=g.evaluate("([t,w,c,k])=>window.shot(t,w,c,k)",[t,w,ev(s["cam"],u),i==0])
                for q,e in zip(A,(".png","_n.jpg")): open(f+e,"wb").write(base64.b64decode(q.split(",",1)[1]))
            print(s["id"],n,"frames %.0fs"%(time.time()-t0),flush=True)
        b.close()
finally: srv.terminate()
