"""BS.1770 K-weighted loudness, small and dependency-light (numpy, scipy)"""
import numpy as np; from scipy.signal import lfilter; from scipy.ndimage import uniform_filter1d
def kw(x):                                                # 48 kHz only
    x=np.atleast_2d(x.T).T.astype(np.float64); y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0); return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=0)
def curve(x,win=.4,hop=480):                              # LUFS every 10 ms
    p=(kw(x)**2).sum(1)*(2 if x.ndim==1 else 1); n=len(p)//hop; return -.691+10*np.log10(np.maximum(uniform_filter1d(p[:n*hop].reshape(n,hop).mean(1),max(1,int(win*100))),1e-10))
def lufs(x,mask=None):
    p=(kw(x)**2).sum(1)*(2 if x.ndim==1 else 1); p=p if mask is None else p[mask]; return -.691+10*np.log10(max(p.mean(),1e-10)) if len(p) else -99.
