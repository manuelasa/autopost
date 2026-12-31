import sys, math, subprocess, numpy as np, cv2
sys.argv=['x']; src=open('reel.py').read().split('# ---- particles')[0]; exec(src)
g_=np.random.default_rng(1); C='/home/claude/autopost/out/clips/'; Y0,CH=560,900
# start, end, video, source second, speed, crop x, crop y, crop width, zoom
S=[(0,2.6,'155125861',40.6,1,600,240,760,.10),(2.6,6.6,'158226586',8.2,1.25,300,90,1080,.05),(6.6,9.2,'158226586',64.3,2.2,470,60,1080,.03),
   (9.2,13.2,'155125861',35.6,1.25,520,60,900,.05),(13.2,19.4,'158226586',77.4,1.18,640,60,1020,.06),(19.4,23.4,'158226586',89,1,640,60,1020,.05)]
CAP=[(0,1.3,'THIS ROCKET IS FALLING'),(1.3,2.6,'STRAIGHT BACK TO EARTH'),(2.6,4.4,'7 MINUTES EARLIER'),(4.4,6.6,'IT BLASTED OFF FROM TEXAS'),(6.6,9.2,'THEN IT TURNED AROUND'),
     (9.2,11.0,"IT'S 232 FEET TALL"),(11.0,13.2,'AND IT HAS NO LANDING LEGS'),(13.2,15.4,'SO A TOWER HAS TO CATCH IT'),(15.4,17.6,'WITH 2 GIANT METAL ARMS'),(17.6,19.4,'CAUGHT. FIRST TRY.')]
l=Image.open('logo.png').convert('RGBA').resize((330,74),Image.LANCZOS); a=np.asarray(l).astype(np.float32)/255; LG=(np.dstack([a[...,:3]*a[...,3:],a[...,3]])*255).astype(np.uint8)
def grade(x):
    x=x.astype(np.float32)/255; x=np.clip(x+.22*(x-.5)*4*x*(1-x),0,1); y=x.mean(2,keepdims=True); return np.clip(y+(x-y)*1.18,0,1)*255
def compose(im,t):
    fr=np.zeros((H,W,3),np.float32); fr[Y0:Y0+CH]=im
    fr[Y0-4:Y0]=fr[Y0+CH:Y0+CH+4]=np.array([233,176,11])
    fr=put(fr,text('SPACEX CAUGHT',150,False),540,345); fr=put(fr,text('A FALLING ROCKET',168),540,480)
    if t<19.4:
        for s,e,c in CAP:
            if s<=t<e: k=(t-s)/.16; fr=put(fr,text(c,112,c.startswith('CAUGHT')),540,1345,1.25-.25*back(k) if k<1 else 1,clamp(k*3))
        fr=put(fr,LG,540,1545)
    else:
        u=t-19.4; fr=put(fr,LG,540,1235,1,clamp(u*4)); fr[Y0:Y0+CH]*=1-.45*clamp(u*3)*0
        fr=pop(fr,u,.1,'FOLLOW US NOW',150,540,1335); fr=pop(fr,u,.7,'FOR THE STORIES\nNOBODY ELSE TELLS YOU',92,540,1570,False)
    return fr
def run(only=None):
    p=None if only else subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-i','m2.wav','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:v','libx264','-preset','fast','-b:v','10M','-maxrate','14M','-bufsize','20M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest','/home/claude/caviar-nexus-real-video-reel.mp4'],stdin=subprocess.PIPE)
    out=[]
    for s,e,v,ss,sp,cx,cy,cw,zz in S:
        cap=cv2.VideoCapture(C+v+'.mp4'); fps=cap.get(5); cap.set(1,int(ss*fps)); pos=int(ss*fps)-1; im=None
        for f in range(round(s*30),round(e*30)):
            t=f/30; want=int((ss+(t-s)*sp)*fps)
            if only and not any(abs(t-q)<.017 for q in only): continue
            if only: cap.set(1,want); pos=want-1
            while pos<want: ok,b=cap.read(); pos+=1; im=b if ok else im
            z=1-zz*(t-s)/(e-s); w=cw*z; h=w*CH/W; x=cx+(cw-w)/2; y=cy+(cw*CH/W-h)/2
            M=np.float32([[W/w,0,-x*W/w],[0,W/w,-y*W/w]]); q=grade(cv2.warpAffine(im[...,::-1],M,(W,CH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT))
            if s and t-s<.2: q=q+(255-q)*(1-(t-s)/.2)**2*.6
            fr=np.clip(compose(q,t),0,255).astype(np.uint8)
            if only: out.append(Image.fromarray(fr).resize((432,768)))
            else: p.stdin.write(fr.tobytes())
    if only:
        sh=Image.new('RGB',(5*436,2*772)); [sh.paste(o,(i%5*436,i//5*772)) for i,o in enumerate(out)]; sh.save('d.jpg',quality=88)
    else: p.stdin.close(); p.wait()
