import numpy as np, wave
SR=44100; D=10.68; N=int(SR*D); t=np.arange(N)/SR
rng=np.random.default_rng(7)
def read(fn):
    w=wave.open(fn); return np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).reshape(-1,2).astype(np.float32)/32768
def bandnoise(lo,hi,n):
    w=rng.standard_normal(n).astype(np.float32); f=np.fft.rfft(w); fr=np.fft.rfftfreq(n,1/SR)
    f*=((fr>lo)&(fr<hi))/np.sqrt(np.maximum(fr,20)/400); return np.fft.irfft(f,n).astype(np.float32)
out=np.zeros((N,2),np.float32)
# arroyo
for ch in range(2):
    s=bandnoise(350,3200,N); s/=np.abs(s).max()
    mod=0.65+0.2*np.sin(2*np.pi*0.23*t+ch)+0.15*np.sin(2*np.pi*0.71*t+ch*2)
    out[:,ch]+=s*mod*0.13
for k in range(int(D*8)):
    st=rng.uniform(0,D-.1); f0=rng.uniform(380,950); d=rng.uniform(.03,.07); n=int(d*SR); i=int(st*SR)
    tt=np.arange(n)/SR; f=f0*(1+tt/d*0.9); b=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt/(d*0.35))*rng.uniform(.015,.04); pan=rng.uniform(.25,.75)
    out[i:i+n,0]+=b*(1-pan); out[i:i+n,1]+=b*pan
# pajaritos
def chirp(f0,f1,d,vib=0):
    n=int(d*SR); tt=np.arange(n)/SR; f=f0+(f1-f0)*(tt/d)**0.7+vib*np.sin(2*np.pi*38*tt); env=np.sin(np.pi*np.clip(tt/d,0,1))**1.6
    ph=2*np.pi*np.cumsum(f)/SR; return (np.sin(ph)+0.18*np.sin(2*ph))*env
tcur=0.4
while tcur<D-0.6:
    pan=rng.uniform(.15,.85); g=rng.uniform(.035,.065); base=rng.uniform(2600,4200); kind=rng.integers(0,3); i=int(tcur*SR)
    for q in range(rng.integers(2,7)):
        c=chirp(base*1.25,base*0.85,rng.uniform(.06,.1)) if kind==0 else chirp(base*0.8,base*1.35,rng.uniform(.05,.08),vib=120) if kind==1 else chirp(base,base*1.08,0.035,vib=300)
        n=len(c)
        if i+n>=N: break
        out[i:i+n,0]+=c*g*(1-pan); out[i:i+n,1]+=c*g*pan; i+=n+int(SR*rng.uniform(.03,.09))
    tcur+=rng.uniform(.9,2.0)
# música suave de fondo
m=read('music.wav')[:N]
if len(m)<N: m=np.vstack([m,np.zeros((N-len(m),2),np.float32)])
fade=np.clip(t/2.5,0,1)**1.5; swell=1+0.4*np.clip((t-8.70)/1.0,0,1)
# (sin música: la canción la reproduce el juego, una sola y continua hasta el menú)
# campanitas del título (8.67 s)
for k,(f,dt) in enumerate([(1046.5,0),(1318.5,.09),(1568,.18),(2093,.30)]):
    i=int((9.10+dt)*SR); n=min(int(2.2*SR),N-i); tt=np.arange(n)/SR
    b=(np.sin(2*np.pi*f*tt)+.35*np.sin(2*np.pi*f*2.01*tt)+.12*np.sin(2*np.pi*f*3*tt))*np.exp(-tt*2.2)*0.07
    pan=0.35+0.1*k; out[i:i+n,0]+=b*(1-pan); out[i:i+n,1]+=b*pan
env=np.clip(t/0.8,0,1)*np.clip((D-t)/0.5,0,1); out*=env[:,None]; out=np.tanh(out*1.1)*0.9
w=wave.open('intro_audio.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()
