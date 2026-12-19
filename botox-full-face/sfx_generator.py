import numpy as np, wave
SR=44100; DUR=15.47
out=np.zeros((int(SR*DUR),2))
rng=np.random.default_rng(7)
def db(x): return 10**(x/20)
def place(sig,t,pan=0.0):
    i=int(t*SR); n=min(len(sig),len(out)-i)
    out[i:i+n,0]+=sig[:n]*(1-max(0,pan)); out[i:i+n,1]+=sig[:n]*(1+min(0,pan))
def lp(x,a):  # one-pole lowpass, a in (0,1) varying allowed
    y=np.zeros_like(x); s=0.0
    a=np.broadcast_to(a,x.shape)
    for k in range(len(x)): s+=a[k]*(x[k]-s); y[k]=s
    return y
def whoosh(d=0.9,peak=-16):
    n=int(d*SR); t=np.arange(n)/n
    env=np.sin(np.pi*t)**2
    cut=0.02+0.10*np.sin(np.pi*t)      # filter opens and closes
    x=lp(lp(rng.standard_normal(n),cut),cut)
    x=x-lp(x,0.004)                      # remove rumble
    x=x/np.abs(x).max()*env
    return x*db(peak)
def chime(peak=-13):
    n=int(1.8*SR); t=np.arange(n)/SR
    x=np.zeros(n)
    for f,a,dl in [(1318.5,1,0),(1975.5,.6,.07),(2637,.45,.14),(3951,.2,.14)]:
        tt=np.clip(t-dl,0,None); on=(t>=dl)
        x+=a*np.sin(2*np.pi*f*tt)*np.exp(-tt*3.2)*on*np.clip(tt*400,0,1)
    return x/np.abs(x).max()*db(peak)
def pop(peak=-20):
    n=int(.12*SR); t=np.arange(n)/SR
    f=900*np.exp(-t*18)+500
    x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*40)
    return x/np.abs(x).max()*db(peak)
place(whoosh(1.0,-15),0.0)
for t in (0.9,1.1): place(pop(),t)
for t in (2.4,9.4): place(whoosh(1.4,-18),t,-0.3)
for t in (4.6,11.6): place(chime(),t)
for t in (6.4,13.4): place(whoosh(1.2,-19),t,0.3)
pk=np.abs(out).max(); print('peak dB',20*np.log10(pk))
w=wave.open('/tmp/claude-0/s/410585645307/scratchpad/work/sfx.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
w.writeframes((np.clip(out,-1,1)*32767).astype('<i2').tobytes());w.close()
