import sys, math, random, subprocess, os, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,'/home/claude/autopost'); import look
cv2.setNumThreads(1)
R='/home/claude/autopost/'; L=R+'out/reels/lebron/'; W,H,F=1080,1920,30
FONT=R+'fonts/BebasNeue.ttf'
clamp=lambda x:max(0.,min(1.,x)); out3=lambda x:1-(1-clamp(x))**3
def back(x): x=clamp(x); return 1+2.2*(x-1)**3+1.2*(x-1)**2
# ---- layers
def person(i,w,mood,hidden=False,fade=0):
    im=Image.open(L+i+'.webp').convert('RGBA'); im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
    p=40; c=Image.new('RGBA',(im.width+2*p,im.height+2*p)); c.paste(im,(p,p)); m=np.asarray(c)[...,3].astype(np.float32)/255
    if hidden:
        t,l=look.MOODS[mood]; rim=np.clip(m-cv2.GaussianBlur(m,(0,0),6),0,1)*(m>.6)
        rgb=np.ones(m.shape+(3,),np.float32)*look.col(t)*.08+(rim*1.9)[...,None]*look.col(l)
    else: rgb=look.lit(c.convert('RGB'),m,mood)
    if fade: m=m*np.clip((m.shape[0]-p-np.arange(m.shape[0]))/fade,0,1)[:,None].astype(np.float32)**1.5
    a=np.dstack([np.clip(rgb,0,1)*m[...,None],m]); return (a*255).astype(np.uint8)
def back_(mood,cx=.5,cy=.33,k=.75,seed=3):
    h,w=2160,1240; t,l=look.MOODS[mood]; o=look.MOODS['ice' if mood in('fire','red','gold') else 'fire'][1]
    b=np.ones((h,w,3),np.float32)*look.col(t)*.75
    b=look.screen(b,look.glow(h,w,w*cx,h*cy,w*.62,l,k)*(.4+.8*look.smoke(h,w,seed)))
    b=look.screen(b,look.glow(h,w,w*1.0,h*.15,w*.5,o,.38)*look.smoke(h,w,seed+1))
    return (np.clip(look.vignette(b,.8),0,1)*255).astype(np.uint8)
def arena(i,cx,mood):
    im=Image.open(L+i+'.webp').convert('RGB'); h=im.height; w=round(h*1240/2160); x=int(im.width*cx-w/2); x=max(0,min(im.width-w,x))
    a=look.f32(im.crop((x,0,x+w,h)).resize((1240,2160),Image.LANCZOS)); a=look.contrast(look.natural(a),.35)
    return (np.clip(look.vignette(a,.7),0,1)*255).astype(np.uint8)
def put(fr,la,x,y,s=1.,al=1.,rot=0.):
    """layer centre at x,y"""
    h,w=la.shape[:2]; M=cv2.getRotationMatrix2D((w/2,h/2),rot,s); M[0,2]+=x-w/2; M[1,2]+=y-h/2
    q=cv2.warpAffine(la,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=(0,0,0,0)).astype(np.float32)
    if al<1: q*=al
    return fr*(1-q[...,3:]/255)+q[...,:3]
def bgframe(b,s,dx=0,dy=0):
    h,w=b.shape[:2]; M=np.float32([[s,0,W/2-s*w/2+dx],[0,s,H/2-s*h/2+dy]])
    return cv2.warpAffine(b,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
# ---- text
@functools.lru_cache(400)
def text(t,size,gold=True):
    f=ImageFont.truetype(FONT,size); lines=t.split('\n'); lh=int(size*.93)
    w=max(int(f.getlength(x)) for x in lines)+80; h=lh*len(lines)+90; m=Image.new('L',(w,h)); d=ImageDraw.Draw(m)
    for n,x in enumerate(lines): d.text((w/2,40+n*lh),x,font=f,fill=255,anchor='ma')
    a=np.asarray(m).astype(np.float32)/255; sh=np.clip(cv2.GaussianBlur(a,(0,0),13)*1.5,0,.88)
    c=look.f32(FOIL.crop((0,0,w,h))) if gold else np.ones((h,w,3),np.float32)
    al=a+sh*(1-a); return (np.dstack([c*a[...,None],al])*255).astype(np.uint8)
FOIL=look.foil(1200,900,(246,224,20),(233,176,11))
def pop(fr,t,t0,s,size,x,y,gold=True,end=None):
    if t<t0 or (end and t>=end): return fr
    k=(t-t0)/.22; return put(fr,text(s,size,gold),x,y,1.55-.55*back(k) if k<1 else 1+.012*(t-t0),clamp(k*2.5))
# ---- particles
rnd=random.Random(7); P=[(rnd.uniform(-60,W+60),rnd.uniform(0,H),rnd.choice([1,1,1.5,2,3,5]),rnd.uniform(90,330),rnd.uniform(0,6.28),rnd.uniform(.35,1)) for _ in range(150)]
def embers(fr,t,c,k=1.):
    im=np.zeros((H//2,W//2,3),np.uint8)
    for x,y,s,v,p,b in P:
        yy=(y-v*t)%(H+80)-40; xx=x+26*math.sin(p+t*1.7); q=tuple(int(min(255,z*b+45*b)) for z in c)
        cv2.line(im,(int(xx/2),int(yy/2)),(int((xx+3*s*math.sin(p+t*4))/2),int((yy+v*.05+s*2)/2)),q,max(1,round(s*.7)),cv2.LINE_AA)
    a=im.astype(np.float32); a=a+cv2.GaussianBlur(a,(0,0),6)*1.5; a=cv2.resize(a,(W,H))*k
    return 255-(255-fr)*(1-np.clip(a,0,255)/255)
g=np.clip((np.arange(H)-930)/330,0,1)[:,None,None].astype(np.float32); SHADE=1-.86*g*g*(3-2*g)
GR=[np.random.default_rng(i).normal(0,4.2,(H//1,W,1)).astype(np.float32) for i in range(5)]
LOGO=None
def logo(w=430):
    f=f'/home/claude/reel/logo.png'; im=Image.open(f).convert('RGBA'); im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
    a=np.asarray(im).astype(np.float32)/255; return (np.dstack([a[...,:3]*a[...,3:],a[...,3]])*255).astype(np.uint8)
# ---- scenes
CUT=[0,3,6,10.5,14.5,18.5,22]
def load(n):
    global A
    if n==0: A=dict(b=back_('red'),p=person('125702741',1180,'red',True,480))
    if n==1: A=dict(b=back_('fire',k=.9),p=person('125702741',1180,'fire',False,480))
    if n==2: A=dict(b=back_('gold',k=.7,seed=9),p=person('154856309',1010,'gold'))
    if n==3: A=dict(b=arena('116076717',.565,'red'))
    if n==4: A=dict(b=back_('ice',k=.85,seed=5),p=person('68932620',1000,'ice'))
    if n==5: A=dict(b=back_('red'),p=person('125702741',1180,'red',True,480),l=logo())
def frame(t):
    n=max(i for i in range(6) if t>=CUT[i]-1e-6); u=t-CUT[n]; d=CUT[n+1]-CUT[n]; M=look.MOODS
    if n in(0,5):
        beat=.018*math.exp(-6*(u%1.0))+.012*math.exp(-6*((u-.25)%1.0)) if n==0 else 0
        s=.93+.035*u+beat; fr=bgframe(A['b'],1.0+.02*u); fr=embers(fr,t,M['red'][1],1.15); fr=put(fr,A['p'],540,830,s); fr=embers(fr,t+9,M['red'][1],.3)*SHADE
        if n==0:
            fr=pop(fr,u+.3,0,'ONE DAY BEFORE\nTURNING 42...',150,540,1230)
            fr=pop(fr,u,1.25,'HE BROKE AN NBA RECORD',104,540,1455,False)
        else:
            fr=put(fr,A['l'],540,1090,1,clamp(u*4))
            fr=pop(fr,u,.15,'FOLLOW US NOW',176,540,1240); fr=pop(fr,u,.75,'OR YOU MAY NEVER\nSEE OUR POSTS AGAIN',112,540,1440,False)
    elif n==1:
        s=1.03-.05*out3(u/.5)+.02*u; fr=bgframe(A['b'],1.02+.02*u); fr=embers(fr,t,M['fire'][1],1.15); fr=put(fr,A['p'],540,830,s); fr=embers(fr,t+9,M['fire'][1],.3)*SHADE
        fr=pop(fr,u,.12,'LEBRON JAMES',216,540,1230); fr=pop(fr,u,1.0,'BROKE HIS OWN AGE RECORD',98,540,1420,False)
    elif n==2:
        x=540+(1-out3(u/.45))*900; fr=bgframe(A['b'],1.03,-22*u); fr=embers(fr,t,M['gold'][1],1.15); fr=put(fr,A['p'],x+8*u,1010-6*u,.92+.02*u,1,0); fr=embers(fr,t+9,M['gold'][1],.3)*(SHADE*.92)
        for i,(v,lab,t0) in enumerate((('16','POINTS',.5),('10','REBOUNDS',1.5),('11','ASSISTS',2.5))):
            if u>=t0:
                k=clamp((u-t0)/.35); num=str(max(0,round(int(v)*out3(k)))); X=215+i*325
                fr=pop(fr,u,t0,' ',10,X,1200); z=1+.35*(1-back((u-t0)/.25)) if u-t0<.25 else 1
                fr=put(fr,text(num,250),X,1210,z); fr=put(fr,text(lab,74,False),X,1355,1,clamp((u-t0)*6))
        fr=pop(fr,u,3.4,"THAT'S A TRIPLE-DOUBLE",106,540,1480)
    elif n==3:
        fr=bgframe(A['b'],1.0+.05*u,0,10*u)*.86; fr=embers(fr,t,M['fire'][1],.8)*SHADE
        k=clamp(u/1.5); e=k*k*(3-2*k); tot=e*(41*365+364); y,dy=(41,364) if k>=1 else (int(tot//365),int(tot%365))
        z=1+.10*math.exp(-7*(u-1.5)) if u>=1.5 else 1
        fr=put(fr,text(f'{y} YEARS\n{dy} DAYS',210),540,1185,z)
        fr=pop(fr,u,1.95,'THE OLDEST PLAYER EVER\nWITH A TRIPLE-DOUBLE',96,540,1500,False)
    elif n==4:
        x=540-(1-out3(u/.45))*900; fr=bgframe(A['b'],1.03,22*u); fr=embers(fr,t,M['ice'][1],1.15); fr=put(fr,A['p'],x-8*u,990-6*u,.92+.02*u); fr=embers(fr,t+9,M['ice'][1],.3)*(SHADE*.92)
        fr=pop(fr,u,.3,'THE CRAZY PART?',170,540,1250,end=1.5)
        fr=pop(fr,u,1.5,'IT WAS THE FASTEST\nOF HIS CAREER',138,540,1235)
        if u>=2.3:
            k=clamp((u-2.3)/.7); s=round(1350*out3(k)); fr=put(fr,text(f'{s//60}:{s%60:02d} MINUTES',120,False),540,1455,1,clamp((u-2.3)*8))
    # impact: flash and shake on each cut
    if n and u<.3:
        fl=(1-u/.3)**2*(.95 if n==1 else .45); fr=fr+(255-fr)*fl
    hits={2:[.5,1.5,2.5],3:[1.5],4:[1.5]}.get(n,[])+([0] if n else [])
    sh=sum(13*math.exp(-11*(u-q)) for q in hits if u>=q)
    if sh>.4: fr=cv2.warpAffine(fr,np.float32([[1.02,0,-.01*W+sh*math.sin(t*95)],[0,1.02,-.01*H+sh*math.cos(t*83)]]),(W,H),borderMode=cv2.BORDER_REPLICATE)
    fr=fr+GR[int(t*F)%5]; return np.clip(fr,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='still':
        cur=None; ims=[]
        for t in map(float,sys.argv[2:]):
            n=max(i for i in range(6) if t>=CUT[i]); 
            if n!=cur: load(n); cur=n
            ims.append(Image.fromarray(frame(t)))
        s=Image.new('RGB',(4*460,((len(ims)+3)//4)*818))
        for i,im in enumerate(ims): s.paste(im.resize((455,809),Image.LANCZOS),(i%4*460,i//4*818))
        s.save('still.jpg',quality=90); ims[int(len(ims)>2)*2].save('full.jpg')
    else:
        n=int(sys.argv[2]); load(n); a,b=round(CUT[n]*F),round(CUT[n+1]*F)
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(F),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-threads','1','-pix_fmt','yuv420p','-g','60',f'tmp{n}.mp4'],stdin=subprocess.PIPE)
        for f in range(a,b): p.stdin.write(frame(f/F).tobytes())
        p.stdin.close(); assert p.wait()==0; os.rename(f'tmp{n}.mp4',f's{n}.mp4')
