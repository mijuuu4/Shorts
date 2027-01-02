# Original score + sound design, fully synthesised (numpy). usage: audio.py WORKDIR
import sys,json,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
W=sys.argv[1];SR=48000;D=47.1667;N=int(D*SR);rng=np.random.default_rng(4)
mus=np.zeros((N,2));fx=np.zeros((N,2));T=lambda d:np.arange(int(d*SR))/SR
def flt(x,k,f,o=2):return sosfilt(butter(o,f,k,fs=SR,output='sos'),x,axis=0)
def add(b,x,t,g=1,pan=0):
    if x.ndim==1:x=np.stack([x*np.sqrt(.5*(1-pan)),x*np.sqrt(.5*(1+pan))],1)*1.2
    i=int(round(t*SR))
    if i<0:x=x[-i:];i=0
    n=min(len(x),N-i)
    if n>0:b[i:i+n]+=x[:n]*g
    if len(x)>n and n>0:          # wrap tails to the start => seamless loop
        r=x[n:][:N];b[:len(r)]+=r*g
nz=lambda d:rng.standard_normal(int(d*SR))
def thud(f=62,d=.5,metal=.5):
    t=T(d);x=np.sin(2*np.pi*(f*t+18*np.exp(-t*40)*-.05))*np.exp(-t*13)+.8*flt(nz(d),'lowpass',260)*np.exp(-t*40)*3
    for q,a in((183,.5),(311,.35),(497,.3),(742,.2),(1130,.12)):x+=metal*a*np.sin(2*np.pi*q*t)*np.exp(-t*(11+q/90))
    return np.tanh(x*1.5)
def scratch(d,br=1):
    t=T(d);x=flt(nz(d),'bandpass',[2300,6800])*(.35+.65*np.abs(np.sin(2*np.pi*23*t+3*np.sin(9*t))));x+=.25*np.sin(2*np.pi*(2900+500*np.sin(t*31))*t)*np.abs(np.sin(t*40));return x*np.minimum(1,t/.02)*np.minimum(1,(d-t)/.04)*br
def riser(d,f0=90,f1=900):
    t=T(d);e=(t/d)**2.4;ph=2*np.pi*np.cumsum(f0*(f1/f0)**(t/d))/SR;return (.25*np.sin(ph)+.2*np.sin(ph*1.498)+.5*flt(nz(d),'highpass',900)*.6)*e*np.minimum(1,(d-t)/.02)
def boom(d=2.4,f=48):
    t=T(d);return np.tanh(2.2*np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-t*16)))/SR)*np.exp(-t*2.1)+.6*flt(nz(d),'lowpass',160)*np.exp(-t*6)*4)
def beep(f=1480,d=.11):t=T(d);return (np.sin(2*np.pi*f*t)+.3*np.sin(4*np.pi*f*t))*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.02)
def whoosh(d=.45):t=T(d);return flt(nz(d),'bandpass',[300,2600])*np.sin(np.pi*t/d)**2
def hiss(d):t=T(d);return flt(nz(d),'highpass',2500)*np.exp(-t*3)*np.minimum(1,t/.02)
def step():t=T(.22);return flt(nz(.22),'lowpass',420)*np.exp(-t*26)*3
def breath(d,inn):t=T(d);return flt(nz(d),'bandpass',[500,1900] if inn else [300,1200])*np.sin(np.pi*t/d)**1.5
# ---- music: drone in D minor with a heartbeat pulse that tightens, loopable
t=np.arange(N)/SR
def lf(c,p=0):return .5+.5*np.sin(2*np.pi*round(c*D)/D*t+p)
fq=lambda f:round(f*D)/D
ch=[(0,17.1,(73.42,110,146.83,174.61)),(17.1,29.17,(58.27,116.54,146.83,174.61)),(29.17,36.29,(69.30,103.83,164.81,207.65)),(36.29,45.71,(61.74,92.5,146.83,185)),(45.71,D,(73.42,110,146.83,174.61))]
for a,b,fs in ch:
    env=np.clip((t-a)/.9+(1 if a==0 else 0),0,1)*np.clip((b-t)/.9+(1 if b==D else 0),0,1)
    for i,f in enumerate(fs):
        for dt,p in((-.4,-.7),(.4,.7)):
            s=sum(np.sin(2*np.pi*fq((f+dt*(1+i*.3))*h)*t+i+h)/h**1.7 for h in(1,2,3,4,5));s*=env*(.35+.65*lf(.11+.03*i,i))*(.5,.32,.2,.15)[i]
            mus[:,0]+=s*(1-p)*.5;mus[:,1]+=s*(1+p)*.5
mus=flt(mus,'lowpass',1500)
beats=[];x=.0
while x<D-.1:
    k=x/D;
    if not(29.9<x<30.8 or 45.2<x<45.9 or 17.1<x<18.3):beats.append(x)
    x+=.86-.38*k
for i,b in enumerate(beats):
    q=T(.35);h=np.sin(2*np.pi*(46*q+1.2*(1-np.exp(-q*30))))*np.exp(-q*15);g=.55+.45*b/D;add(mus,h,b,1.0*g);add(mus,h,b+.17,.55*g)
# ticking ostinato from "I had to warn her"
x=30.85;i=0
while x<45.2:
    q=T(.25);f=(587.3,698.5,587.3,554.4)[i%4]/(1 if i%8<4 else 2);add(mus,(np.sin(2*np.pi*f*q)+.4*np.sin(2*np.pi*f*2.01*q))*np.exp(-q*22),x,.10+.13*(x-30.85)/14,.5*(-1)**i);x+=.215;i+=1
# lonely high motif
for a,f,d in((2.3,587.3,2),(3.4,440,2.2),(17.3,523.25,2),(18.4,466.16,2.4),(27.0,554.4,2),(39.0,493.9,2.4)):
    q=T(d+1);add(mus,np.sin(2*np.pi*f*q+.8*np.sin(2*np.pi*4.6*q)*.3)*np.minimum(1,q/.25)*np.exp(-q*1.1),a,.13,.2)
# ---- sound effects
for k in(0,.36,.72):add(fx,thud(58,.6,.55),k,.95)
for i in range(5):add(fx,thud(62,.45,.3),4.35+i*.4545,.22,.3)
for i,c in enumerate((2.08,4.21,6.04,8.21,10.75,12.71,14.96,17.1,19.04,21.71,25.42,26.71,38.71,40.5,42.25,43.75)):add(fx,whoosh(.4),c-.2,.10,(-.5,.5)[i%2])
add(fx,boom(2.2),2.08,.38);add(fx,flt(nz(1.7),'highpass',3000)*.05,4.25,.5)        # CCTV hiss
add(fx,beep(1900,.05),4.25,.2);add(fx,boom(1.6,42),9.55,.35);add(fx,riser(1.2),8.6,.16)
add(fx,scratch(.55),10.85,.17,.2);add(fx,scratch(.5),11.55,.17,.1);add(fx,scratch(.45),12.15,.17,.2)
for i in range(6):add(fx,beep(1480,.12),12.72+i/2.4,.17)
add(fx,hiss(1.4),15.45,.20);q=T(.9);add(fx,(np.sign(np.sin(2*np.pi*55*q))*.2+flt(nz(.9),'lowpass',500)*.6)*np.sin(np.pi*q/.9)**.5,15.5,.28);add(fx,thud(70,.5,.4),16.25,.4)
for c in(17.45,18.25,18.95):add(fx,step(),c,.4)
for i,c in enumerate((17.3,18.5)):add(fx,breath(.7,i==0),c,.20)
add(fx,step(),20.5,.9);add(fx,flt(nz(.5),'bandpass',[700,3000])*np.exp(-T(.5)*9),20.5,.25);add(fx,boom(1.3,40),20.55,.28)
add(fx,riser(.7,200,1400),21.75,.2);add(fx,thud(44,1.1,.9),22.43,1.15);add(fx,boom(2,50),22.43,.75)
add(fx,beep(880,.07),23.75,.2);add(fx,beep(392,.16),23.99,.34);add(fx,beep(330,.28),24.2,.34);add(fx,thud(90,.3,.9),24.0,.45)
for i in range(4):add(fx,step(),25.5+i*.37,.55);add(fx,breath(.3,i%2==0),25.5+i*.37,.25)
add(fx,riser(2.3,70,1100),26.9,.24);add(fx,boom(3,38),29.2,.95)
q=T(2.2);st=sum(np.sin(2*np.pi*f*q*(1+.002*np.sin(30*q+f)))for f in(1109,1175,1245,1661))*np.exp(-q*1.6);add(fx,st,29.2,.055);add(fx,breath(.45,True),30.15,.5)
for a,b in((31.0,.5),(31.6,.45),(32.15,.6),(32.85,.5),(33.45,.45)):add(fx,scratch(b),a,.24,.15)
add(fx,beep(2100,.03),34.3,.2);add(fx,riser(1.9,60,700),34.4,.24)
for c in(36.41,36.62,36.84):add(fx,thud(120,.25,1.0),c,.35);add(fx,flt(nz(.12),'highpass',2000)*np.exp(-T(.12)*30),c,.3)
add(fx,boom(3,41),36.84,.85)
for i in range(7):add(fx,scratch(.5),38.5+i*.27,.035+.01*i,(-1)**i*.8)   # ghosts of every earlier loop
for i in range(5):add(fx,thud(75,.3,.25),40.55+i*.36,.34,-.4)
for i in range(11):add(fx,beep(1480,.10),42.27+i/3.2,.15+.005*i)
add(fx,breath(.6,True),42.4,.35);add(fx,breath(.6,False),43.2,.35);add(fx,riser(2.9,55,1300),42.9,.32)
for k in(45.96,46.38,46.78):add(fx,thud(58,.6,.55),k,1.0)
# reverb on fx
q=T(1.6);ir=np.stack([nz(1.6),nz(1.6)],1)*np.exp(-q*4.2)[:,None];ir=flt(ir,'lowpass',3200);ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(fx[:,c],ir[:,c]) for c in(0,1)],1);w=wet[:N].copy();w[:len(wet)-N]+=wet[N:];fx=fx+.32*w
# voice: gentle helmet-radio body + tiny room
v,sr=sf.read(W+'/tts/vo.wav');v=resample_poly(v,2,1);v=np.pad(v,(0,max(0,N-len(v))))[:N];v=flt(v,'highpass',85);v=v+.22*flt(v,'bandpass',[2200,5200]);v/=np.abs(v).max();v=np.tanh(v*1.9)/np.tanh(1.9)
r=fftconvolve(v,ir[:int(.5*SR),0]*np.exp(-q[:int(.5*SR)]*7))[:N];v=v+.07*r
e=np.abs(v);k=int(.12*SR);e=np.convolve(e,np.ones(k)/k,'same');duck=1-.62*np.clip(e/.10,0,1)
mus*=.30/np.abs(mus).max()*1.5;mix=mus*duck[:,None]+fx*.55*(1-.68*np.clip(e/.10,0,1))[:,None]+v[:,None]*.78
sf.write(W+'/mix.wav',np.tanh(mix*.95),SR);rms=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9);print('voice',rms(v*.78),'music',rms(mus*duck[:,None]),'fx',rms(fx*.62))

bed=mix-v[:,None]*.78;bm=bed.mean(1);o=[]
for i,(a,b) in enumerate(json.load(open(W+'/tts/words.json'))['lines']):
    a,b=int(a*SR),int(b*SR);o.append(float(round(rms(flt(v,"highpass",250)[a:b]*.78)-rms(flt(bm,"highpass",250)[a:b]),1)))
print('speech-to-bed dB per line',o)
