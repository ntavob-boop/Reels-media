import os,cv2,numpy as np,subprocess,glob,sys,math
from PIL import Image,ImageDraw,ImageFont
W,H,FPS=1080,1920,30
GREEN=(24,74,62);TERRA=(168,84,52);CREAM=(243,235,224);WHITE=(255,253,250);INK=(28,40,36);PEACH=(240,190,158)
I='/usr/share/fonts/opentype/inter/';L='/usr/share/fonts/truetype/google-fonts/Lora-Italic-Variable.ttf'
def inter(s,w='Regular'): return ImageFont.truetype(f'{I}Inter-{w}.otf',s)
def lora(s):
    f=ImageFont.truetype(L,s); return f
EM=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109)
def emoji(ch,s):
    im=Image.new('RGBA',(136,128),(0,0,0,0)); ImageDraw.Draw(im).text((0,0),ch,font=EM,embedded_color=True); return im.resize((int(s*1.06),s),Image.LANCZOS)
def rich(txt,size,col,acc,maxw,weight='Regular',lh=1.24,align='c'):
    """*accent* -> Lora italic. returns list of RGBA np line images"""
    toks=[];on=False
    for k,part in enumerate(txt.split('*')):
        for w in part.split():
            if toks and w[0] in ',.?!:': toks[-1]=(toks[-1][0]+w,toks[-1][1])
            else: toks.append((w,k%2==1))
    f1=inter(size,weight);f2=lora(int(size*1.08));sp=size*0.27
    def wd(t): return size*1.06 if t[0] in '👆🙂' else (f2 if t[1] else f1).getlength(t[0])
    # balanced wrap
    def wrap(mw):
        ls=[[]];x=0
        for t in toks:
            w=wd(t)
            if ls[-1] and x+w>mw: ls.append([]);x=0
            ls[-1].append(t);x+=w+sp
        return ls
    n=len(wrap(maxw));mw=maxw
    while mw>200 and len(wrap(mw-20))==n and max(wd(t) for t in toks)<mw-20: mw-=20
    out=[]
    for ln in wrap(mw):
        w=sum(wd(t) for t in ln)+sp*(len(ln)-1);h=int(size*lh)
        im=Image.new('RGBA',(int(w)+24,h+24),(*col,0));d=ImageDraw.Draw(im);x=12;base=12+int(size*0.98)
        for t in ln:
            if t[0] in '👆🙂': im.alpha_composite(emoji(t[0],size),(int(x),12+int(size*.08)))
            else: d.text((x,base),t[0],font=f2 if t[1] else f1,fill=acc if t[1] else col,anchor='ls')
            x+=wd(t)+sp
        out.append(np.array(im))
    return out,int(size*lh)
def paste(fr,rg,x,y,a=1.0):
    x,y=int(round(x)),int(round(y));h,w=rg.shape[:2]
    x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0 or a<=0: return
    s=rg[y0-y:y1-y,x0-x:x1-x];al=(s[...,3:4].astype(np.float32)*(a/255))
    roi=fr[y0:y1,x0:x1];roi[:]=(roi*(1-al)+s[...,:3]*al).astype(np.uint8)
def ease(t): t=min(1,max(0,t)); return 1-(1-t)**3
def io(t): t=min(1,max(0,t)); return t*t*(3-2*t)
def text(fr,block,cy,t,still=False,cx=W/2,dt=.07,a=1):
    ls,lh=block;y=cy-lh*len(ls)/2
    for i,l in enumerate(ls):
        p=1 if still else ease((t-i*dt)/.3)
        paste(fr,l,cx-l.shape[1]/2,y+i*lh-12+(1-p)*36,p*a)
def rrect(w,h,r,col,a=255,shadow=0):
    s=shadow;im=Image.new('L',((w+2*s)*2,(h+2*s)*2),0);ImageDraw.Draw(im).rounded_rectangle((2*s,2*s,2*(w+s)-1,2*(h+s)-1),2*r,fill=255)
    m=np.array(im.resize((w+2*s,h+2*s),Image.LANCZOS));o=np.zeros((h+2*s,w+2*s,4),np.uint8)
    if s:
        sh=cv2.GaussianBlur(m,(0,0),s/2.6).astype(np.float32)*.38;ma=m/255.
        al=ma*a+sh*(1-ma);o[...,3]=al.astype(np.uint8)
        for c in range(3): o[...,c]=(col[c]*(ma*a/np.maximum(al,1))).clip(0,255)
    else: o[...,:3]=col;o[...,3]=(m*(a/255)).astype(np.uint8)
    return o
def load(p): return cv2.cvtColor(cv2.imread(p),cv2.COLOR_BGR2RGB)
def card(img,w,r=18,s=40):
    h=int(img.shape[0]*w/img.shape[1]);g=cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA);o=rrect(w,h,r,(0,0,0),255,s)
    m=o[s:s+h,s:s+w,3:4]/255.;o[s:s+h,s:s+w,:3]=(g*m).astype(np.uint8) if 0 else g
    return o
V=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','v')
def vlen(p): return float(subprocess.run(['ffprobe','-v','error','-select_streams','a','-show_entries','stream=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout)
class Out:
    """music = имя видео из v/, откуда взять звук. Оно должно быть не короче нового."""
    def __init__(s,path,dur,music):
        m=f'{V}/{music}.mp4';assert vlen(m)>=dur-.15,(music,'короче видео',vlen(m),dur)
        s.name=path;s.p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',m,'-map','0:v','-map','1:a','-af',f'apad,afade=t=out:st={dur-.6:.2f}:d=0.6','-t',f'{dur:.3f}','-c:v','libx264','-profile:v','high','-level','4.0','-preset','fast','-crf','19','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',path],stdin=subprocess.PIPE)
    def w(s,f): s.p.stdin.write(f.tobytes())
    def close(s): s.p.stdin.close();assert s.p.wait()==0;print(s.name,'ok',flush=True)
