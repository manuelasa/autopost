import numpy as np, wave
SR=48000; D=22.0; N=int(SR*D); mix=np.zeros((N,2)); rg=np.random.default_rng(4)
def add(t,x,g=1.,pan=0.):
    i=int(t*SR); x=x[:max(0,N-i)]; mix[i:i+len(x),0]+=x*g*(1-max(0,pan)); mix[i:i+len(x),1]+=x*g*(1+min(0,pan))
T=lambda d:np.arange(int(SR*d))/SR
def lp(x,fc):
    f=np.fft.rfft(x); q=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(f/(1+(q/fc)**4),len(x))
def hp(x,fc): return x-lp(x,fc)
def kick(a=150,b=46,d=.38): t=T(d); return np.tanh(2.2*np.sin(2*np.pi*(b*t+(a-b)/28*(1-np.exp(-28*t))))*np.exp(-8*t))
def boom(d=2.4): t=T(d); return np.tanh(2.6*np.sin(2*np.pi*(34*t+46/9*(1-np.exp(-9*t))))*np.exp(-1.9*t))+lp(rg.normal(0,1,len(t)),900)*np.exp(-5*t)*.9
def clap(): t=T(.25); return hp(lp(rg.normal(0,1,len(t)),7000),900)*(np.exp(-22*t)+.5*np.exp(-60*np.abs(t-.02)))
def hat(d=.05): t=T(d); return hp(rg.normal(0,1,len(t)),7500)*np.exp(-70*t)
def bass(f,d): t=T(d); return np.tanh(1.8*np.sin(2*np.pi*f*t))*np.minimum(1,t/.01)*np.minimum(1,(d-t)/.05)
def pad(fs,d):
    t=T(d); x=sum(sum(np.sin(2*np.pi*f*k*(1+.0015*j)*t+j)/k for k in range(1,9)) for f in fs for j in(-1,0,1)); return lp(x,1100)*np.minimum(1,t/.4)*np.minimum(1,(d-t)/.4)
def stab(fs,d=.5): t=T(d); return lp(sum(np.sign(np.sin(2*np.pi*f*t)) for f in fs),2600)*np.exp(-7*t)
def riser(d): t=T(d); x=rg.normal(0,1,len(t)); return hp(x,1500)*(t/d)**3+np.sin(2*np.pi*(200*t+500*t**2/d))*(t/d)**3*.35
def rev(d): return boom(d)[::-1]*np.linspace(0,1,len(T(d)))**2
def tick(f=2600): t=T(.03); return np.sin(2*np.pi*f*t)*np.exp(-160*t)
A,C,E_,F_,G=220,261.63,329.63,174.61,196
# mystery opening: heartbeat, low drone, riser
for b in (0,1,2): add(b,kick(70,40,.4),.75); add(b+.25,kick(64,38,.35),.5)
add(0,pad([A/2,C/2,E_/2],3.1),.028); add(1.0,riser(2.0),.16); add(1.25,boom(1.2),.35); add(2.2,rev(.8),.35)
# beat 120 bpm from the reveal
prog=[([A,C,E_],55),([F_,A,C],43.65),([C,E_,G*2],65.4),([G,B:=246.94,293.66],49)]
bar=0;t0=3.0
while t0<18.5:
    ch,r=prog[bar%4]; d=min(2.0,18.5-t0); add(t0,pad(ch,d+.2),.030)
    for k in (0,.75,1.0,1.75):
        if t0+k<18.5: add(t0+k,kick(),.72)
    for k,l in ((0,.7),(.75,.22),(1.0,.45),(1.5,.45)):
        if t0+k<18.5: add(t0+k,bass(r,l),.27)
    for k in (.5,1.5):
        if t0+k<18.5: add(t0+k,clap(),.34)
    for i in range(16):
        if t0+i/8<18.5 and (i%2==0 or i in(7,13,15)): add(t0+i/8,hat(),.13 if i%4 else .18,.3 if i%2 else -.3)
    for i,n in enumerate((0,1,2,1,0,2,1,2)):
        if t0+i/4<18.5: add(t0+i/4,stab([ch[n]*2],.3),.030,.4*(-1)**i)
    bar+=1;t0+=2
for t in (3,6,10.5,14.5,18.5): add(t,boom(),.62)
for t in (5.4,9.9,13.9,17.9): add(t,riser(.6),.10); add(t,rev(.6),.22)
for i,t in enumerate((6.5,7.5,8.5)): add(t,boom(.7),.45); add(t,stab([A*2**(i*4/12),A*2**((i*4+7)/12)]),.13)
add(9.4,stab([A*2,C*2,E_*2],.9),.12)
for k in np.linspace(0,1,34): add(10.5+1.5*k,tick(1900+900*k),.16)
add(12.0,boom(),.6); add(16.0,boom(1.4),.5)
for k in np.linspace(0,1,14): add(16.8+.7*k,tick(),.16)
add(17.5,stab([A*2,E_*2],.7),.12)
# ending: heartbeat returns so the Reel loops cleanly
for b in (18.5,19.5,20.5,21.5): add(b,kick(70,40,.4),.7); add(b+.25,kick(64,38,.35),.45)
add(18.5,pad([A/2,C/2,E_/2],3.5),.034); add(19.25,boom(1.2),.35)
mix=np.tanh(mix*1.15); mix/=np.abs(mix).max()/.89; k=int(.05*SR); mix[-k:]*=np.linspace(1,0,k)[:,None]
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes())
