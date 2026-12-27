"""painter.py - the painted look, as a library.
Images are float32 BGR, 804x1920, linear-ish light. Build a shot back to front: world -> word() -> person() -> pas() -> finish() -> bars().
Every function takes t in seconds so nothing on screen is ever frozen. Test sheet: python3 painter.py demo out.png"""
import cv2,numpy as np,math,sys,os,subprocess,functools
W,H=1920,804; FPS=24; F=os.environ.get("CHAR_DIR","chars")+"/"      # folder with <shot>_<frame>.png and _n.jpg from characters.js
FONT=os.environ.get("TITLE_FONT","")          # a .ttf you may use, e.g. Cinzel (SIL OFL)
cv2.setNumThreads(1); rg=np.random.default_rng(7)
cl=lambda x,a=0.,b=1.:min(b,max(a,x)); mix=lambda a,b,u:a+(b-a)*u
def ss(a,b,x): u=cl((x-a)/(b-a)); return u*u*(3-2*u)
eo=lambda u:1-(1-cl(u))**3
hx=lambda s:np.array([int(s[i:i+2],16)/255 for i in(5,3,1)],np.float32)   # '#rrggbb' digits -> BGR
def C(s): return hx(s)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def fbm(w,h,oct_=5,sd=0,base=4):
    r=np.random.default_rng(sd); o=np.zeros((h,w),np.float32); a=1;s=0
    for k in range(oct_):
        n=base*2**k; g=r.random((max(2,n*h//w+2),n+2)).astype(np.float32); o+=a*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC); s+=a; a*=.55
    o/=s; return (o-o.min())/(o.max()-o.min())
FOG=fbm(2880,1206,5,3); FOG2=fbm(2880,1206,6,9,6); BR=fbm(W,H,6,21,40)
sx=cv2.resize(rg.random((H//3,W//20)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); BRUSH=cv2.GaussianBlur(sx,(0,0),1.2)-.5
DX=(cv2.GaussianBlur(rg.standard_normal((H,W)).astype(np.float32),(0,0),5)*22); DY=(cv2.GaussianBlur(rg.standard_normal((H,W)).astype(np.float32),(0,0),5)*22)
MAP_X=(xx+DX*.55).astype(np.float32); MAP_Y=(yy+DY*.55).astype(np.float32)
VIG_BASE=np.clip(((xx-W/2)/(W*.62))**2+((yy-H/2)/(H*.72))**2,0,1.3)**1.4
def fog(t,vx=18,vy=0,sc=0): o=FOG if sc==0 else FOG2; x=int(200+vx*t)%900; y=int(120+vy*t)%380; return o[y:y+H,x:x+W]
def grad(v,*cols):                       # luminance painting -> one colour family
    n=len(cols)-1; lut=np.zeros((256,3),np.float32)
    for i in range(256): u=i/255*n; k=min(n-1,int(u)); lut[i]=cols[k]+(cols[k+1]-cols[k])*(u-k)
    return lut[np.clip(v*255,0,255).astype(np.uint8)]
def glow(im,x,y,r,col,k): 
    s=4; g=np.exp(-(((xx[::s,::s]-x)**2+(yy[::s,::s]-y)**2)/(2*r*r))).astype(np.float32)*k; im+=cv2.resize(g,(W,H))[...,None]*col; return im
def shafts(im,x,y,a0,a1,col,k,t,n=9,sd=0):
    s=4; ang=np.arctan2(yy[::s,::s]-y,xx[::s,::s]-x); d=np.hypot(xx[::s,::s]-x,yy[::s,::s]-y); q=np.zeros_like(d)
    for i in range(n): c=a0+(a1-a0)*((i*.618+sd)%1)+.02*math.sin(t*.6+i); q+=np.exp(-((ang-c)/(.018+.03*((i*.37)%1)))**2)*(.5+.5*((i*.71)%1))
    im+=cv2.resize((q*np.exp(-d/900)*k).astype(np.float32),(W,H))[...,None]*col; return im
def aa(shape,fn,s=1): m=np.zeros(shape,np.uint8); fn(m); return m.astype(np.float32)/255
def poly(m,p,c=255): cv2.fillPoly(m,[np.round(np.array(p)*8).astype(np.int32)],c,cv2.LINE_AA,3)
def over(im,mask,col): return im*(1-mask[...,None])+col*mask[...,None]
def xf(a,s,dx,dy,rot=0,w=W,h=H,inter=cv2.INTER_LINEAR):
    M=cv2.getRotationMatrix2D((a.shape[1]/2,a.shape[0]/2),rot,s); M[0,2]+=w/2-a.shape[1]/2+dx; M[1,2]+=h/2-a.shape[0]/2+dy; return cv2.warpAffine(a,M,(w,h),flags=inter)
# ---------------------------------------------------------------- people
@functools.lru_cache(12)
def ch(shot,i):
    a=cv2.imread(f"{F}{shot}_{i:03d}.png",-1); n=cv2.imread(f"{F}{shot}_{i:03d}_n.jpg"); a=a.astype(np.float32)/255; return a,n.astype(np.float32)/127.5-1
def person(im,shot,i,s=1,dx=0,dy=0,L=(-.7,.35,.5),Lc=C('#ffffff'),R=(.8,.3,-.4),Rc=C('#ffffff'),amb=C('#101018'),e=1.,rk=1.,flat=None,blur=0,rot=0,skin=1.0,cast=(14,16),tint=None,shadow=True):
    a,n=ch(shot,i); A=a[...,3]; alb=np.power(np.maximum(a[...,:3],0),1.35)*1.55
    if flat is not None: col=np.zeros_like(alb)+flat
    else: col=None
    N=n[...,::-1]; N=np.stack([N[...,0],N[...,1],N[...,2]],2); nv=lambda v:np.array(v,np.float32)/np.linalg.norm(v); L_,R_=nv(L),nv(R)
    d=N@L_; dif=np.clip((d+.04)/.34,0,1); dif=dif*dif*(3-2*dif)*(.72+.28*np.clip(d,0,1)); lum=alb.max(2); hair=((lum<.10)&(A>.5)).astype(np.float32)
    if flat is None:
        if cast: M=np.float32([[1,0,cast[0]*(-np.sign(L_[0]))],[0,1,cast[1]]]); sh=cv2.GaussianBlur(cv2.warpAffine(hair,M,(hair.shape[1],hair.shape[0])),(0,0),3); dif*=1-.62*sh*(1-hair)
        base=alb+hair[...,None]*C('#2a2830')*.35; 
        if tint is not None: base=base*(1-.35)+base.mean(2,keepdims=True)*tint*.35*2
        col=np.minimum(base,.75)*(amb*1.6+dif[...,None]*Lc*e*1.55); sp=np.clip(N@nv(np.array(L_)+np.array([0,0,1])),0,1)**26; col+=sp[...,None]*Lc*(.05+.12*hair[...,None])*dif[...,None]
    fr=np.clip(1-np.abs(N[...,2]),0,1)**1.7*np.clip(N@R_*1.5+.15,0,1); col=col+fr[...,None]*Rc*rk*(1.1 if flat is None else .9)
    P=np.dstack([col*A[...,None],A]).astype(np.float32); P=xf(P,s,dx,dy,rot,inter=cv2.INTER_AREA if s<.8 else cv2.INTER_LINEAR)
    if blur: P=cv2.GaussianBlur(P,(0,0),blur)
    if shadow:
        ys,xs=np.where(P[...,3]>.25)
        if len(ys):
            fy=int(ys.max()); fx=int(xs[ys>=fy-12].mean()) if np.any(ys>=fy-12) else int(xs.mean()); fw=max(18,int((xs.max()-xs.min())*.32))
            sm=np.zeros((H,W),np.float32); cv2.ellipse(sm,(fx-int(L_[0]*14),min(H-2,fy)),(fw,max(7,int(fw*.18))),0,0,360,1.,-1,cv2.LINE_AA); sm=cv2.GaussianBlur(sm,(0,0),11); im=im*(1-.46*sm[...,None])
    return im*(1-P[...,3:])+P[...,:3]
# ---------------------------------------------------------------- finish
def kuwa(im,r):
    # Exact 4-quadrant Kuwahara using 3 shared box blurs (instead of 13) -> identical pixels, ~3-4x faster
    k=(r+1,r+1); g=im.mean(2); pm=cv2.copyMakeBorder(im,r,r,r,r,cv2.BORDER_REFLECT); pg=cv2.copyMakeBorder(g,r,r,r,r,cv2.BORDER_REFLECT)
    bm=cv2.blur(pm,k,anchor=(0,0)); bg=cv2.blur(pg,k,anchor=(0,0)); bv_all=cv2.blur(pg*pg,k,anchor=(0,0))-bg*bg
    out=None; bv=None
    for sy,sx in((r,r),(r,0),(0,r),(0,0)):
        m=bm[sy:sy+H,sx:sx+W]; v=bv_all[sy:sy+H,sx:sx+W]
        if out is None: out,bv=m,v
        else: q=v<bv; out=np.where(q[...,None],m,out); bv=np.where(q,v,bv)
    return out
def mblur(im,dx,dy=0):
    n=int(max(1,math.hypot(dx,dy))); 
    if n<3: return im
    k=np.zeros((n|1,n|1),np.float32); c=(n|1)//2; a=math.atan2(dy,dx); cv2.line(k,(int(c-math.cos(a)*c),int(c-math.sin(a)*c)),(int(c+math.cos(a)*c),int(c+math.sin(a)*c)),1,1); return cv2.filter2D(im,-1,k/k.sum())
def zblur(im,k,cx=W/2,cy=H/2):
    o=im.copy()
    for i in range(1,6): M=np.float32([[1+k*i/5,0,-cx*k*i/5],[0,1+k*i/5,-cy*k*i/5]]); o+=cv2.warpAffine(im,M,(W,H),borderMode=cv2.BORDER_REFLECT)
    return o/6
def finish(im,n,t,sh=(0,0,0),paint=5,vg=.55,haze=None,grade=None,halation=.22,chroma=1.2):
    if paint: k=kuwa(im,paint); k=cv2.remap(k,MAP_X,MAP_Y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); im=im*.28+k*.72; im=im*(1+BRUSH[...,None]*.13)
    if haze is not None: im=im+haze
    q=cv2.resize(np.clip(im-.55,0,3),(W//4,H//4),interpolation=cv2.INTER_AREA); b=cv2.GaussianBlur(q,(0,0),7)*.55+cv2.GaussianBlur(q,(0,0),28)*.55; im=im+cv2.resize(b,(W,H))
    if halation>0:                                        # 35mm cinema film halation: warm crimson-orange bleed around bright highlights
        hi=cv2.resize(np.clip(im.max(2)-.72,0,2),(W//4,H//4),interpolation=cv2.INTER_AREA); hal=cv2.resize(cv2.GaussianBlur(hi,(0,0),11),(W,H)); im=im+hal[...,None]*C('#ff4a18')*halation
    im*=(1-vg*VIG_BASE)[...,None]
    im=1-np.exp(-np.maximum(im,0)*1.28); im=np.clip(im*1.10-.006,0,1); im=im+(im-im.mean(2,keepdims=True))*.06
    if grade=="teal_amber":
        lum=im.mean(2,keepdims=True); im=np.clip(im+(1-lum)*C('#041012')*.18+lum*C('#140a02')*.14,0,1)
    elif grade=="violet_silver":
        lum=im.mean(2,keepdims=True); im=np.clip(im+(1-lum)*C('#0c0618')*.18+lum*C('#0a0e16')*.12,0,1)
    if chroma>0:                                          # subtle anamorphic edge chromatic aberration (center stays razor-sharp)
        c_=max(1,int(round(chroma))); em=np.clip(VIG_BASE*1.15,0,1).astype(np.float32); r_sh=np.roll(im[...,2],c_,1); b_sh=np.roll(im[...,0],-c_,1)
        im=im.copy(); im[...,2]=im[...,2]*(1-em)+r_sh*em; im[...,0]=im[...,0]*(1-em)+b_sh*em
    M=cv2.getRotationMatrix2D((W/2,H/2),sh[2],1.03); M[0,2]+=sh[0]; M[1,2]+=sh[1]; im=cv2.warpAffine(im,M,(W,H),borderMode=cv2.BORDER_REFLECT)
    r=np.random.default_rng(n//2); g=cv2.resize(r.standard_normal((H//2,W//2)).astype(np.float32),(W,H))*.011; im=im+g[...,None]
    return im
def wireframe_dissolve(im,u,col=C('#40e8ff')):
    """Signature investigative reveal: painted world dissolves into glowing cyan wireframe edges."""
    e=ss(0,1,u); g=cv2.Canny((np.clip(im.mean(2),0,1)*255).astype(np.uint8),35,110).astype(np.float32)/255
    wf=cv2.GaussianBlur(g,(0,0),1.5)[...,None]*col*1.6+cv2.GaussianBlur(g,(0,0),9)[...,None]*col*.8
    return im*(1-e*.85)+wf*e
def rack_focus(im_bg,im_fg,u,max_bl=12):
    """Cinema lens focus pull from foreground (u=0) to background (u=1)."""
    e=ss(0,1,u); b_bg=max(0.1,(1-e)*max_bl); b_fg=max(0.1,e*max_bl)
    bg=cv2.GaussianBlur(im_bg,(0,0),b_bg) if b_bg>.6 else im_bg
    fg=cv2.GaussianBlur(im_fg,(0,0),b_fg) if b_fg>.6 else im_fg
    return bg,fg
def sweep_light(im,u,col,w=220,k=.45,sl=.35):
    cx=mix(-w,W+w,ss(0,1,u)); m=np.exp(-(((xx-cx)-(yy-H*.5)*sl)/w)**2).astype(np.float32); return im+m[...,None]*col*k
def motes(im,t,col,n=48,wind=22.,k=.55,sd=13):
    r=np.random.default_rng(sd); m=np.zeros((H,W),np.float32)
    for i in range(n):
        x=(r.uniform(0,W)+t*wind*r.uniform(.4,1.3))%W; y=(r.uniform(0,H)-t*r.uniform(6,18)+12*math.sin(t*.9+i))%H
        rad=int(r.integers(2,7)); cv2.circle(m,(int(x),int(y)),rad,float(r.uniform(.35,1.)),-1,cv2.LINE_AA)
    return im+cv2.GaussianBlur(m,(0,0),2.5)[...,None]*col*k
def parallax_fg(im,t,speed=140.,col=C('#020408'),n=3,w=130,bl=28):
    for i in range(n):
        x=W-((t*speed+i*(W+360)/n)%(W+360))+180; im=pas(im,x,w,col,bl=bl,sl=.05)
    return im
def cam_move(im,u,mode="push",amt=.08):
    e=ss(0,1,u)
    if mode=="push": return xf(im,1+amt*e,0,0)
    if mode=="pull": return xf(im,1+amt*(1-e),0,0)
    if mode=="pan_r": return xf(im,1+amt,-amt*W*(e-.5),0)
    if mode=="pan_l": return xf(im,1+amt,amt*W*(e-.5),0)
    if mode=="dutch": return xf(im,1+amt,0,0,rot=amt*35*(e-.5))
    return im
def whip_pan(imA,imB,u):
    e=ss(0,1,u); sh=int((1-abs(2*e-1))*95); src=imA if e<.5 else imB; return mblur(src,max(3,sh),0)
def wipe_pillar(imA,imB,u,col=C('#020408')):
    e=ss(0,1,u); cx=mix(W+180,-180,e); out=np.where(xx[...,None]>cx,imB,imA); return pas(out,cx-90,180,col,bl=22)
def flash_cut(im,u,col=C('#fff0d8')):
    k=max(0.,1-u*5.); return im*(1-k*.7)+col*(k*.7)
def hand(t,a=5,r=.12): return (a*(math.sin(t*1.7)+.5*math.sin(t*3.9+1)),a*.7*(math.sin(t*2.1+2)+.5*math.sin(t*4.7)),r*math.sin(t*1.3))
def quake(t,t0,a): k=a*math.exp(-max(0,t-t0)*9); return (k*math.sin(t*151),k*math.cos(t*127),k*.03*math.sin(t*97))
# ---------------------------------------------------------------- words that live in the scene
from PIL import Image,ImageDraw,ImageFont
def _load_font(size):
    for fp in (FONT, "DejaVuSerif-Bold.ttf", r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"):
        if fp:
            try: return ImageFont.truetype(fp, size)
            except OSError: pass
    return ImageFont.load_default()
@functools.lru_cache(64)
def glyphs(s,size,tr,f='c7'):
    F_=_load_font(size); d=ImageDraw.Draw(Image.new("L",(8,8))); ws=[d.textlength(c,font=F_) for c in s]; w=int(sum(ws)+tr*(len(s)-1))+80; h=int(size*1.5); o=[]; x=40
    for c,q in zip(s,ws): i=Image.new("L",(w,h),0); ImageDraw.Draw(i).text((x,h*.12),c,font=F_,fill=255); o.append(np.array(i,np.float32)/255); x+=q+tr
    return o,w,h
def word(im,s,cx,cy,size,col,k=1.,tr=.12,letters=None,sc=1.,foggy=.45,t=0,glow_=.5,bl=0,f='c7',mask=None,rot=0,occ=None):
    G,w,h=glyphs(s,size,int(size*tr),f); a=[1.]*len(G) if letters is None else [letters(i,len(G)) for i in range(len(G))]; m=np.zeros_like(G[0])
    for g,q in zip(G,a): m+=g*q
    M=cv2.getRotationMatrix2D((w/2,h*.56),rot,sc); M[0,2]+=cx-w/2; M[1,2]+=cy-h*.56; m=cv2.warpAffine(m,M,(W,H),flags=cv2.INTER_LINEAR)
    if bl>.4: m=cv2.GaussianBlur(m,(0,0),bl)
    m=m*(1-foggy+foggy*1.5*np.clip(fog(t,46,0,1)*1.25-.12,0,1))*(.82+.5*BR)          # fog drifts across the letters
    if mask is not None: m=m*mask
    if occ is not None: m=m*(1-occ)
    m=np.clip(m*k,0,1.4); im=im*(1-.75*np.clip(m,0,1)[...,None])+m[...,None]*col*1.15
    if glow_: im=im+cv2.resize(cv2.GaussianBlur(cv2.resize(m,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),7),(W,H))[...,None]*col*glow_
    return im
# ---------------------------------------------------------------- worlds
def corridor(t,z0,pal,lamp,k_end=1.,flick=None,n=15,ex=W/2,ey=H*.46):
    v=np.zeros((H,W),np.float32); d=np.hypot((xx-ex)/1.5,yy-ey); v+=.62*k_end*np.exp(-d/150)+.20*np.exp(-d/420)
    v+= .10*fog(t,30)*np.exp(-d/600); v[yy>ey]*=1; g=1.45
    for i in range(n-1,-1,-1):
        z=(i*2.4-z0%2.4)+.55
        if z<=.08: continue
        s=430/z; fg=math.exp(-z*.105); 
        lit=1 if flick is None else flick(i+int(z0//2.4),t)
        def dr(m):
            for sd in(-1,1):
                x0=ex+sd*s*1.55; x1=ex+sd*s*2.0; poly(m,[(x0,ey-s*1.30),(x0+sd*s*.10,ey-s*1.42),(ex+sd*s*4,ey-s*1.42),(ex+sd*s*4,ey+s*1.05),(x0,ey+s*1.0)])
            poly(m,[(ex-s*4,ey-s*3),(ex+s*4,ey-s*3),(ex+s*4,ey-s*1.34),(ex-s*4,ey-s*1.34)])
        if s*1.55>W: continue
        m=aa((H,W),dr); m=cv2.GaussianBlur(m,(0,0),max(.6,(s/430-1)*3+.6)) if s>330 or z>14 else m
        v=v*(1-m)+m*(1-fg)*.24*(.6+.8*fog(t,10,0,1))
        if lit>0:                                             # a lamp strip on every frame, soft
            for sd in(-1,1): x=ex+sd*s*1.52; mm=aa((H,W),lambda q:poly(q,[(x,ey-s*1.05),(x+sd*s*.05,ey-s*1.05),(x+sd*s*.05,ey+s*.55),(x,ey+s*.55)])); v+=mm*lit*.75*fg; v+=cv2.resize(cv2.GaussianBlur(cv2.resize(mm,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),max(1,s/30)),(W,H))*lit*.8*fg*lamp
    fl=yy>ey+18; ref=cv2.GaussianBlur(cv2.flip(np.roll(v,int(-(2*ey-H)),0),0),(0,0),sigmaX=3,sigmaY=26); a=np.clip((yy-ey-18)/90,0,1); v=v*(1-a*.88)+ref*a*.60*(.5+.8*FOG2[:H,:W]); 
    return grad(np.clip(v,0,1),*pal)
def tower_layer(sd,base,hmin,hmax,wmin,wmax,win):
    r=np.random.default_rng(sd); w=2700; m=np.zeros((H,w),np.uint8); L=np.zeros((H,w),np.uint8); x=-20
    while x<w:
        tw=r.integers(wmin,wmax); th=r.integers(hmin,hmax); y=base-th; cv2.rectangle(m,(x,y),(x+tw,H),255,-1)
        k=r.random()
        if k<.35: poly(m,[(x+tw*.2,y),(x+tw*.5,y-th*.35),(x+tw*.8,y)]); cv2.line(m,(x+tw//2,int(y-th*.30)),(x+tw//2,int(y-th*.55)),255,2)
        elif k<.6: cv2.rectangle(m,(int(x+tw*.25),int(y-th*.14)),(int(x+tw*.75),y),255,-1); cv2.ellipse(m,(x+tw//2,int(y-th*.14)),(int(tw*.25),int(tw*.2)),0,180,360,255,-1)
        elif k<.75: cv2.line(m,(x+tw//3,y),(x+tw//3,y-60),255,3)
        for yy_ in range(y+12,H-10,win[1]):
            for x_ in range(x+7,x+tw-6,win[0]):
                if r.random()<win[2]: cv2.rectangle(L,(x_,yy_),(x_+win[3],yy_+win[4]),int(r.integers(110,255)),-1)
        x+=tw+r.integers(-12,16)
    return m.astype(np.float32)/255,L.astype(np.float32)/255
CITY=[tower_layer(1,560,160,360,50,120,(11,14,.10,3,4)),tower_layer(2,640,150,420,70,170,(14,17,.12,4,6)),tower_layer(3,740,120,430,110,240,(19,23,.10,6,9)),tower_layer(4,860,120,330,180,380,(30,34,.07,9,13))]
def city(t,u,pal,wc,on=lambda x,d,t:1.,rise=0.,back=None,mid=None):
    v=.30*np.exp(-((yy-H*.62)/210)**2)+.10+.10*fog(t,14); v+=.42*np.exp(-(((xx-W*.60)/300)**2+((yy-H*.60)/170)**2)); im=grad(np.clip(v,0,1),*pal)
    im=shafts(im,W*.60,H*.60,-2.6,-.5,C(wc),.10,t,7)
    if back: im=back(im)
    for d,(m,L) in enumerate(CITY):
        if d==1 and mid: im=mid(im)
        dx=int(280-(u-.5)*(24+d*58)); dy=int(rise*(12+d*44)*(1-u)); M=np.float32([[1,0,-dx],[0,1,dy]]); mm=cv2.warpAffine(m,M,(W,H),borderMode=cv2.BORDER_REPLICATE); LL=cv2.warpAffine(L,M,(W,H))
        dep=[.62,.40,.22,.08][d]; fg=np.clip(v*dep*1.1+.02,0,1); im=over(im,mm,1)*0+im*(1-mm[...,None])+grad(fg,*pal)*mm[...,None]
        w_=LL*on(xx,d,t)*mm*[.45,.7,.95,1.0][d]; im+=w_[...,None]*C(wc)*1.25; im+=cv2.resize(cv2.GaussianBlur(cv2.resize(w_,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),3+d),(W,H))[...,None]*C(wc)*.9
        hz=np.clip(np.exp(-((yy-H*(.70+.07*d))/120)**2)*(.15+.5*fog(t,20+16*d,0,d%2)),0,1)*(.42-.08*d); im=im*(1-hz[...,None])+grad(np.full((H,W),.62,np.float32)*(.7+.5*fog(t,30)),*pal)*hz[...,None]
    return im
def ring(cx,cy,r0,r1,teeth,th,ang,holes=0,spokes=0):
    m=np.zeros((H,W),np.uint8); P=[]
    for i in range(teeth):
        for f_,r in((0,r1),(.32,r1),(.42,r1+th),(.90,r1+th)): a=ang+(i+f_)/teeth*2*math.pi; P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    if teeth: poly(m,P)
    else: cv2.circle(m,(int(cx*8),int(cy*8)),int(r1*8),255,-1,cv2.LINE_AA,3)
    cv2.circle(m,(int(cx*8),int(cy*8)),int(r0*8),0,-1,cv2.LINE_AA,3)
    for i in range(spokes): a=ang+i/spokes*2*math.pi; w=r1*.07; n_=(-math.sin(a)*w,math.cos(a)*w); q=(cx+r0*1.05*math.cos(a),cy+r0*1.05*math.sin(a)); poly(m,[(cx+n_[0],cy+n_[1]),(q[0]+n_[0],q[1]+n_[1]),(q[0]-n_[0],q[1]-n_[1]),(cx-n_[0],cy-n_[1])])
    for i in range(holes): a=ang+(i+.5)/holes*2*math.pi; r=(r0+r1)/2; cv2.circle(m,(int((cx+r*math.cos(a))*8),int((cy+r*math.sin(a))*8)),int((r1-r0)*.24*8),0,-1,cv2.LINE_AA,3)
    return m.astype(np.float32)/255
def metal(im,m,cx,cy,base,hi,la,k=1.):
    a=np.arctan2(yy-cy,xx-cx); s=.30+.70*np.clip(np.cos((a-la)),0,1)**2+.25*np.clip(np.cos(2*(a-la)+.6),0,1)**6; e=np.clip(m-np.roll(np.roll(m,5,0),5,1),0,1); e2=np.clip(m-np.roll(np.roll(m,-4,0),-4,1),0,1)
    s=s*(.72+.5*BR); shd=cv2.GaussianBlur(np.roll(np.roll(m,16,0),12,1),(0,0),9); im=im*(1-.65*np.clip(shd-m,0,1)[...,None]); return im*(1-m[...,None])+(base*s[...,None]*k)*m[...,None]+(e*1.0+e2*.25)[...,None]*hi
def machine(t,u,core,pal,la,spin=1.,z=1.,op=0.):
    cx,cy=W*.5,H*.5; v=.10+.12*fog(t,25)+.5*np.exp(-np.hypot(xx-cx,yy-cy)/320)*core; im=grad(np.clip(v,0,1),*pal); b,h_=pal[2]*.55,pal[3]
    for r0,r1,tt,th,sp,ho,sk in((560,760,44,34,.10,0,0),(395,520,30,26,-.17,10,0),(250,362,22,20,.30,0,0),(120,214,14,16,-.52,0,5)):
        im=metal(im,ring(cx,cy,r0*z,r1*z,tt,th*z,t*sp*spin+op*sp*6,ho,sk),cx,cy,b,h_*.75,la)
    im=glow(im,cx,cy,70*z,pal[3],1.5*core); im=glow(im,cx,cy,260*z,pal[3],.45*core); return shafts(im,cx,cy,-math.pi,math.pi,pal[3],.55*core,t,16)
def door(t,o,pal,cx=W*.5,z=1.):
    v=.03+.06*fog(t,20); w=130*z*o; top=H*.5-330*z; bot=H*.5+250*z; im=grad(np.clip(v,0,1),*pal)
    m=aa((H,W),lambda q:poly(q,[(cx-w,top),(cx+w,top),(cx+w,bot),(cx-w,bot)])); g=cv2.resize(cv2.GaussianBlur(cv2.resize(m,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),14),(W,H)); g2=cv2.resize(cv2.GaussianBlur(cv2.resize(m,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),38),(W,H))
    im+=(g*1.0+g2*2.6)[...,None]*pal[3]*(.6+.8*fog(t,40,0,1))[...,None]
    fl=aa((H,W),lambda q:poly(q,[(cx-w,bot),(cx+w,bot),(cx+w*4.2+90,H+40),(cx-w*4.2-90,H+40)])); im+=(cv2.GaussianBlur(fl,(0,0),9)*np.exp(-(yy-bot)/260).clip(0,1)*.75)[...,None]*pal[3]
    return im+m[...,None]*pal[3]*2.6
def pas(im,x,w,col,bl=26,sl=.06): m=aa((H,W),lambda q:poly(q,[(x,-20),(x+w,-20),(x+w+H*sl,H+20),(x+H*sl,H+20)])); return over(im,cv2.GaussianBlur(m,(0,0),bl),col)
TEAL=[C('#02070a'),C('#0a2a30'),C('#2f7f80'),C('#d6fff2')]; VIO=[C('#04040c'),C('#1a1838'),C('#5a5a9a'),C('#dfe4ff')]; OLI=[C('#05070a'),C('#1c2a1e'),C('#7f8a48'),C('#ffe9a8')]
BLU=[C('#02050c'),C('#0c2444'),C('#2f86c4'),C('#e2fbff')]; RED=[C('#080204'),C('#3a0a10'),C('#b02a24'),C('#ffd0a0')]; AMB=[C('#080402'),C('#3a1a0a'),C('#c06a24'),C('#ffeec0')]; GRN=[C('#030806'),C('#10281e'),C('#4a8a5e'),C('#e8ffd8')]
K0=C('#000000')

# ---------------------------------------------------------------- nature, roads, vehicles, animals
def sky(t,pal,sun=None,k=.5):
    v=.12+.55*np.clip(1-yy/(H*.72),0,1)[::-1]*0+.10*fog(t,10)+k*np.clip(yy/(H*.62),0,1)**2*.6; im=grad(np.clip(v,0,1),*pal)
    return glow(glow(im,sun[0],sun[1],46,pal[3],1.6),sun[0],sun[1],260,pal[3],.35) if sun else im
@functools.lru_cache(32)
def _ridge(sd,rough,w=2700):
    r=np.random.default_rng(sd); n=2; y=np.array([0.,0.]); a=1.
    while n<w: m=(y[:-1]+y[1:])/2+r.uniform(-a,a,len(y)-1); z=np.empty(len(y)*2-1); z[::2]=y; z[1::2]=m; y=z; n=len(y); a*=rough
    y=np.interp(np.linspace(0,1,w),np.linspace(0,1,len(y)),y); return (y-y.min())/(y.max()-y.min())
def mountains(im,t,u,pal,base=.62,n=4,snow=True,seed=0):
    """n ridges, far ones pale and slow, near ones dark and fast; fog lies between them"""
    for d in range(n):
        q=_ridge(30+d+seed,.52+.03*d); dx=int(300-(u-.5)*(18+46*d)); y0=H*(base+.10*d)-q[dx:dx+W]*H*(.42-.07*d); m=np.clip(yy-y0[None,:],0,1); g=np.gradient(cv2.GaussianBlur(q[None].astype(np.float32),(0,0),5)[0])*150; dp=np.clip(yy-y0[None,:],0,H); ii=lambda sl:np.clip(xx+dx+dp*sl+22*(BR-.5),0,len(q)-1).astype(int); fl=np.clip(.45+.55*g[ii(.55)]+.45*g[ii(-.38)],0,1).astype(np.float32); fl=cv2.GaussianBlur(fl,(0,0),2.2)*(.65+.7*BR)
        c=[.46,.32,.20,.08][min(3,d+4-n)]; im=im*(1-m[...,None])+grad(np.clip(c*(.75+.5*fl),0,1).astype(np.float32),*pal)*m[...,None]
        if snow and d<n-1: s=np.clip(1-(yy-y0[None,:])/(H*.075*(1+.6*BR)),0,1)*m*fl*np.clip((H*(base+.04)-yy)/(H*.2),0,1); im+=s[...,None]*pal[3]*.38
        hz=np.exp(-((yy-H*(base+.10*d+.02))/70)**2)*(.25+.5*fog(t,16+10*d,0,d%2)); im=im*(1-hz[...,None]*.5)+grad(np.full((H,W),.55,np.float32),*pal)*hz[...,None]*.5
    return im
def water(im,t,y0,pal,k=.62,wind=1.):
    """everything above y0 is reflected, broken by ripples that grow towards the camera, with a glitter path"""
    y0=int(y0); h=H-y0; d=(np.arange(h)/h)[:,None].astype(np.float32); X=np.repeat(np.arange(W,dtype=np.float32)[None],h,0); Yr=np.arange(h,dtype=np.float32)[:,None]
    f=1/(d*.9+.06); rip=np.sin(f*9-t*1.6+X*.004)+.6*np.sin(f*15+t*2.3-X*.011)+.5*np.sin(f*23-t*3.1+X*.021); mx=X+rip*d*13*wind; my=np.clip(y0-1-Yr*.92+rip*d*9*wind,0,y0-1)+np.zeros_like(X)
    r=cv2.remap(im,mx,my.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); r=cv2.GaussianBlur(r,(0,0),sigmaX=1.6,sigmaY=5); gl=np.clip(rip-1.15,0,1)*np.clip(r.mean(2)*2.2,0,1); o=im.copy(); o[y0:]=r*k+grad(np.full((h,W),.12,np.float32),*pal)*(1-k)+gl[...,None]*pal[3]*.55; return o
@functools.lru_cache(16)
def _tree(sd,kind):
    r=np.random.default_rng(sd); m=np.zeros((700,520),np.uint8)
    if kind=="pine":
        cv2.rectangle(m,(254,560),(266,699),255,-1)
        for i in range(26): y=60+i*20; w=8+i*7.2; pts=[(260,y-34)]+[(260+w*(1-2*j/8)*r.uniform(.82,1.12),y+r.uniform(0,16)) for j in range(9)]; poly(m,pts)
    else:
        def br(x,y,a,l,w,d):
            x2,y2=x+l*math.cos(a),y-l*math.sin(a); cv2.line(m,(int(x),int(y)),(int(x2),int(y2)),255,max(1,int(w)),cv2.LINE_AA)
            if d==0 or l<9:
                if kind=="leaf": [cv2.circle(m,(int(x2+r.normal(0,14)),int(y2+r.normal(0,12))),int(r.integers(4,10)),255,-1,cv2.LINE_AA) for _ in range(5)]
                return
            for s in(-1,1): br(x2,y2,a+s*r.uniform(.20,.46),l*r.uniform(.70,.80),w*.66,d-1)
        br(260,699,math.pi/2+r.uniform(-.06,.06),132 if kind=='leaf' else 146,20,8)
    return m.astype(np.float32)/255
def tree(im,x,y,h,col,t=0,kind="leaf",sd=1,wind=1.,bl=0):
    """foot at (x,y), height h in pixels; the crown sways, the trunk does not"""
    m=_tree(sd,kind); q=np.linspace(1,0,700)[:,None]**1.6; X,Y=np.meshgrid(np.arange(520,dtype=np.float32),np.arange(700,dtype=np.float32)); m=cv2.remap(m,X+(q*wind*(9*math.sin(t*1.1+sd)+4*np.sin(t*2.7+Y*.02+sd))).astype(np.float32),Y,cv2.INTER_LINEAR)
    s=h/700; M=np.float32([[s,0,x-260*s],[0,s,y-699*s]]); m=cv2.warpAffine(m,M,(W,H),flags=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR); return over(im,cv2.GaussianBlur(m,(0,0),bl) if bl else m,col)
def road(im,t,pal,ey,speed=9.,ex=W/2,w=.95,wet=.35):
    """a road to the horizon at ey; dashes run towards us; wet asphalt mirrors the sky"""
    y=np.clip((yy-ey)/(H-ey),1e-3,1); z=1/y; hw=W*w*y*.5; m=(yy>ey)*np.clip((hw-np.abs(xx-ex))/3+.5,0,1); base=grad(np.clip(.09+.10*BR+.10*(1-y),0,1),*pal)
    if wet: rf=cv2.GaussianBlur(cv2.flip(np.roll(im,int(H-2*ey),0),0),(0,0),sigmaX=4,sigmaY=30); base=base*(1-wet)+rf*wet
    dash=((z*2.2+t*speed)%1<.42)*np.clip((W*.007*y*2.2-np.abs(xx-ex))/2+.5,0,1); edge=np.clip((W*.006*y*2-np.abs(np.abs(xx-ex)-hw*.93))/2+.5,0,1); im=im*(1-m[...,None])+base*m[...,None]; return im+((dash+edge*.6)*m*np.clip(y*3,0,1))[...,None]*pal[3]*.45
def car(im,x,y,s,col,t,pal,rim=1.,left=False):
    """side view, wheels turning, body riding on its springs, lights cutting the fog; s = length in pixels"""
    k=s/400; sg=-1 if left else 1; by=y+1.5*math.sin(t*13)*k; P=lambda p,yb: [(x+sg*(a-200)*k,yb+(b-110)*k) for a,b in p]
    body=[(4,84),(6,58),(24,50),(96,44),(138,12),(168,4),(252,4),(286,16),(322,44),(378,52),(396,64),(396,86),(388,94),(8,94)]; win=[(150,42),(172,14),(206,13),(206,42)],[(216,42),(216,13),(248,14),(284,42)]
    m=aa((H,W),lambda q:poly(q,P(body,by))); wn=aa((H,W),lambda q:[poly(q,P(w_,by)) for w_ in win]); ed=np.clip(m-np.roll(m,int(max(2,3*k)),0),0,1); im=over(im,m,col); im=im+(ed*rim)[...,None]*pal[3]*.9; im=over(im,wn*.92,pal[1]*.7+pal[3]*.10)
    for a in(84,314):
        cx,cy=x+sg*(a-200)*k,y-20*k; w_=aa((H,W),lambda q:cv2.circle(q,(int(cx*8),int(cy*8)),int(30*k*8),255,-1,cv2.LINE_AA,3)); im=over(im,w_,C('#050507')); rm=aa((H,W),lambda q:[cv2.line(q,(int(cx),int(cy)),(int(cx+17*k*math.cos(t*14*sg+i*1.257)),int(cy+17*k*math.sin(t*14*sg+i*1.257))),255,max(1,int(4*k)),cv2.LINE_AA) for i in range(5)]+[cv2.circle(q,(int(cx),int(cy)),int(19*k),255,max(1,int(2*k)),cv2.LINE_AA)]); im=over(im,rm*.7,pal[2])
    hx_,hy=x+sg*192*k,by-46*k; b=aa((H,W),lambda q:poly(q,[(hx_,hy),(hx_+sg*900*k,hy-90*k),(hx_+sg*900*k,hy+150*k)])); b=cv2.GaussianBlur(b,(0,0),14)*np.exp(-np.abs(xx-hx_)/(420*k)); im+=(b*(.25+.6*fog(t,60,0,1)))[...,None]*C('#ffe6b0')*.8; im=glow(im,hx_,hy,15*k,C('#fff2d0'),1.8); return glow(im,x-sg*194*k,by-44*k,13*k,C('#ff2a1a'),1.3)
def birds(im,t,col,n=14,cx=.5,cy=.25,s=1.,sd=3):
    r=np.random.default_rng(sd); m=np.zeros((H,W),np.uint8)
    for i in range(n): x=(cx+.055*(i-n/2)*r.uniform(.7,1.2)+.02*t)*W; y=(cy+.012*abs(i-n/2)+r.uniform(-.03,.03))*H+6*math.sin(t*1.3+i); f=math.sin(t*(8+r.uniform(-1,1))+i*1.7); w=15*s*r.uniform(.7,1.2); poly(m,[(x-w,y-f*w*.7),(x-w*.35,y-w*.10),(x,y+w*.12),(x+w*.35,y-w*.10),(x+w,y-f*w*.7),(x+w*.35,y+w*.12),(x,y+w*.34),(x-w*.35,y+w*.12)])
    return over(im,m.astype(np.float32)/255,col)
def beast(im,x,y,s,col,t,pal,kind="horse",gait=1.,left=False,rim=.8):
    """horse, wolf or deer silhouette on a four-beat walk or two-beat run (gait>1.6); feet at y, s = body length"""
    k=s/200; sg=-1 if left else 1; H_={"horse":(1.,1.0,1.),"wolf":(.62,.62,.75),"deer":(1.02,.82,.6)}[kind]; lh=112*H_[0]; w=2*math.pi*(1.05 if gait<=1.6 else 2.1)*t; ph=[0,.5,.25,.75] if gait<=1.6 else [0,.12,.52,.64]; bob=(3 if gait<=1.6 else 10)*math.sin(2*w); by=y-lh*k+bob*k*.6
    X=lambda a:x+sg*a*k; m=np.zeros((H,W),np.uint8); th=43*H_[2]
    ell=lambda a,b,rx,ry,an=0:cv2.ellipse(m,(int(X(a)*8),int((by+b*k)*8)),(int(rx*k*8),int(ry*k*8)),an*sg,0,360,255,-1,cv2.LINE_AA,3)
    ell(0,-th*.55,88,th*.86); ell(62,-th*.70,34,th*.98); ell(-64,-th*.68,36,th*1.0)
    nd=.10*math.sin(w+.6); hx_,hy=(138+6*nd,-96*H_[1]) if kind!="wolf" else (128,-46); poly(m,[(X(40),by-th*1.42*k),(X(66),by-th*1.62*k),(X((66+hx_)/2-8),by+((hy-th*1.6)/2-10)*k),(X(hx_-22),by+(hy-16)*k),(X(hx_+8),by+(hy+18)*k),(X((92+hx_)/2+3),by+((hy-10)/2+12)*k),(X(98),by-th*.25*k)]); poly(m,[(X(hx_-24),by+(hy-18)*k),(X(hx_+8),by+(hy-14)*k),(X(hx_+50),by+(hy+20)*k),(X(hx_+44),by+(hy+36)*k),(X(hx_),by+(hy+22)*k)]); poly(m,[(X(hx_-18),by+(hy-12)*k),(X(hx_-10),by+(hy-40)*k),(X(hx_+2),by+(hy-12)*k)])
    if kind=="deer": [cv2.line(m,(int(X(hx_-8+a)),int(by+(hy-14+b)*k)),(int(X(hx_-8+c)),int(by+(hy-14+d)*k)),255,max(1,int(5*k)),cv2.LINE_AA) for a,b,c,d in((0,0,-16,-46),(-16,-46,6,-84),(-10,-30,16,-50),(-16,-46,-40,-70))]
    if kind=="horse": poly(m,[(X(48),by-th*1.4*k),(X(hx_-30),by+(hy-22)*k),(X(hx_-40+8*math.sin(w)),by+(hy+20)*k),(X(44),by-th*.9*k)])
    q=8*math.sin(w*.5+1); poly(m,[(X(-92),by-th*1.25*k),(X(-122-q),by-th*.4*k),(X(-118-q*1.6),by+(50 if kind!="deer" else -10)*k),(X(-98),by-th*.3*k)])
    for i,(a,o) in enumerate(((58,ph[0]),(70,ph[1]),(-66,ph[2]),(-54,ph[3]))):
        p=w+o*2*math.pi; A=(.34 if gait<=1.6 else .72); sw=math.sin(p)*A; lift=max(0,math.cos(p)); front=i<2; L1=lh*.5; kx=a+L1*math.sin(sw); ky=L1*math.cos(sw)-6; bend=(-1 if front else 1)*lift*(.55 if gait<=1.6 else 1.1); s2=sw+(-bend if front else bend)*(1 if front else -1)*(-1 if front else 1); fx=kx+lh*.54*math.sin(sw-lift*(.5 if gait<=1.6 else 1.)); fy=ky+lh*.54*math.cos(sw-lift*(.5 if gait<=1.6 else 1.))
        for (p0,p1,w0,w1) in(((a,-12),(kx,ky),15*H_[2]+3,7*H_[2]+2),((kx,ky),(fx,fy),7*H_[2]+2,4.5*H_[2]+1.5)): poly(m,[(X(p0[0]-w0),by+p0[1]*k),(X(p0[0]+w0),by+p0[1]*k),(X(p1[0]+w1),by+p1[1]*k),(X(p1[0]-w1),by+p1[1]*k)])
        poly(m,[(X(fx-7),by+(fy-5)*k),(X(fx+7),by+(fy-5)*k),(X(fx+10),by+(fy+5)*k),(X(fx-7),by+(fy+5)*k)])
    f=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),max(.8,4.2*k)); thin=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),max(.6,1.6*k)); f=np.maximum(np.clip((f-.44)*7,0,1),np.clip((thin-.5)*5,0,1)*(yy>by+20*k)); f=np.maximum(f,np.clip((thin-.35)*4,0,1)*(yy<by-th*1.9*k)) if kind=='deer' else f
    e=np.clip(f-np.roll(np.roll(f,int(max(2,3*k)),0),int(-2*k*sg),1),0,1); return over(im,f,col)+(e*rim)[...,None]*pal[3]
def rain(im,t,k=.5,sl=.16):
    r=np.random.default_rng(int(t*24)); m=np.zeros((H,W),np.uint8)
    for _ in range(420): x,y,l=r.integers(-80,W+80),r.integers(-60,H),r.integers(16,60); cv2.line(m,(int(x),int(y)),(int(x-l*sl),int(y+l)),int(r.integers(60,200)),1,cv2.LINE_AA)
    return im+(m.astype(np.float32)/255*k)[...,None]*np.clip(im.mean()*2+.25,0,1)
FIRE=fbm(1024,2048,5,77,11); FIRE=np.vstack([FIRE,FIRE[::-1]])
def fire(im,x,y,s,t,k=1.):
    """hand-drawn flame: flat tones, tongues that tear off and rise"""
    h=np.clip((y-yy)/s,0,1.5); g=lambda f,v,o:FIRE[((yy*f+t*v+o)%4095).astype(int),((xx-x)*f*300/s+512).astype(int)%1024]; f=300/s
    n1,n2=g(f*.8,300,0),g(f*1.7,620,900); dx=(xx-x)+((n1-.5)*1.5+.10*math.sin(t*7))*s*.55*h; w=s*(.40*np.clip(1-h/1.25,0,1)**.62+1e-3); v=(1-(np.abs(dx)/w)**1.6)*(1.15-.55*h)+(n2-.55)*1.5*np.clip(h*1.6,0,1)
    v=cv2.GaussianBlur((np.clip(v,0,1)*(yy<y)*(h<1.25)).astype(np.float32),(0,0),1.3); q=np.floor(v*4.99)/4; m=np.clip(v*6-.3,0,1)[...,None]
    im=im*(1-m)+grad(q,C('#8a1c08'),C('#d8400e'),C('#ff7d1e'),C('#ffc650'),C('#fff2c4'))*m*k*.95; return glow(im,x,y-s*.32,s*.95,C('#ff7a28'),.30*k*(.85+.15*math.sin(t*17)))
def bars(im): o=np.zeros((1080,W,3),np.uint8); o[138:942]=(np.clip(im,0,1)*255+.5).astype(np.uint8); return o
class Writer:
    """with Writer("out.mp4","sound.wav") as w: w.add(im)   (im = result of finish())"""
    def __init__(s,o,snd=None): s.p=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080","-r",str(FPS),"-i","-"]+(["-i",snd,"-map","0:v","-map","1:a","-c:a","aac","-b:a","256k"] if snd else [])+["-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",o],stdin=subprocess.PIPE)
    def add(s,im): s.p.stdin.write(cv2.cvtColor(bars(im),cv2.COLOR_BGR2RGB).tobytes())
    def __enter__(s): return s
    def __exit__(s,*a): s.p.stdin.close(); s.p.wait()
def demo(out,t=1.3):
    S=[]
    im=mountains(sky(t,VIO,(1300,190)),t,.5,VIO,.60); im=water(im,t,H*.80,VIO); S.append(birds(im,t,C('#0a0a18')))
    im=mountains(sky(t,AMB,(980,330),.8),t,.4,AMB,.56,3,False); im=road(im,t,AMB,H*.60); im=tree(im,250,H*.86,560,C('#0a0503'),t,"leaf",2); im=tree(im,1700,H*.94,700,C('#080402'),t,"bare",5); S.append(car(im,1010,H*.90,430,C('#140a08'),t,AMB))
    im=grad(np.clip(.10+.35*np.exp(-((yy-H*.55)/200)**2)+.15*fog(t,20),0,1).astype(np.float32),*TEAL)
    for i in range(16): im=tree(im,(i*137)%2000-20,H*(.74+.02*(i%3)),330+40*(i%4),grad(np.full((1,1),.30,np.float32),*TEAL)[0,0],t,"pine",i%5,.4,2)
    for i in range(6): im=tree(im,i*390-30,H*1.02,640+60*(i%3),C('#020a0b'),t,"pine",i+7,.6)
    im=beast(im,760,H*.90,270,C('#01070a'),t,TEAL,"deer"); S.append(rain(beast(im,1300,H*.92,230,C('#01070a'),t,TEAL,"wolf",1.,True),t,.35))
    im=mountains(sky(t,OLI,(500,240),.7),t,.6,OLI,.66,3); S.append(fire(beast(beast(im,620,H*.93,330,C('#070a06'),t,OLI,"horse",2.),1180,H*.96,390,C('#050704'),t+.23,OLI,"horse",2.),1720,H*.97,260,t))
    S=[finish(i,k,t) for k,i in enumerate(S)]; S=[cv2.resize((np.clip(i,0,1)*255).astype(np.uint8),(960,402),interpolation=cv2.INTER_AREA) for i in S]; cv2.imwrite(out,np.vstack([np.hstack(S[:2]),np.hstack(S[2:])]))
if __name__=="__main__" and len(sys.argv)>2 and sys.argv[1]=="demo": demo(sys.argv[2])
