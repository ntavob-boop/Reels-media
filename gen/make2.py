"""python3 gen/make2.py spec2.json v [ИМЯ...]  — новый визуал (с 24.12.2026). Описание: README.md, раздел «Новый визуал».
Стили: story (плашки на размытом фоне), photo (плашки поверх фото/видео Нади из gen/my), note (записка от руки), big (крупный текст, рубрика #N)."""
import json,random
from eng import *
D=os.path.dirname(os.path.abspath(__file__));FD=f'{D}/fonts/'
CTA0=CTA='Подробнее в шапке профиля 👆'  # spec: "cta" меняет строку на последнем экране
def vf(p,s,wg):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_axes([wg])
    except Exception: pass
    return f
FONTS={'interB':lambda s:inter(s,'Bold'),'interS':lambda s:inter(s,'SemiBold'),'cav':lambda s:vf(FD+'Caveat.ttf',s,560),
       'cavB':lambda s:vf(FD+'Caveat.ttf',s,700),'play':lambda s:vf(FD+'Playfair.ttf',s,520),'unb':lambda s:vf(FD+'Unbounded.ttf',s,800),'lora':lambda s:lora(s)}
def toks(txt):
    t=[]
    for k,part in enumerate(txt.split('*')):
        for w in part.split():
            if t and w[0] in ',.?!:»' : t[-1]=(t[-1][0]+w,t[-1][1])
            else: t.append((w,k%2==1))
    return t
def lines(txt,size,col,acc,maxw,f1='interB',f2=None,lh=1.22,accsize=1.0):
    """-> [(RGBA np, word_count)], line height. *акцент* другим цветом (и шрифтом f2)."""
    T=toks(txt);a=FONTS[f1](size);b=FONTS[f2 or f1](int(size*accsize));sp=size*.27
    def wd(t): return size*1.06 if t[0]=='👆' else (b if t[1] else a).getlength(t[0])
    ls=[[]];x=0
    for t in T:
        w=wd(t)
        if ls[-1] and x+w>maxw: ls.append([]);x=0
        ls[-1].append(t);x+=w+sp
    if len(ls)>1 and len(ls[-1])==1 and len(ls[-2])>2: ls[-1].insert(0,ls[-2].pop())
    out=[];h=int(size*lh)
    for ln in ls:
        w=sum(wd(t) for t in ln)+sp*(len(ln)-1);im=Image.new('RGBA',(int(w)+24,h+24),(*col,0));d=ImageDraw.Draw(im);x=12;base=12+int(size*.98)
        for t in ln:
            if t[0]=='👆': im.alpha_composite(emoji('👆',size),(int(x),12+int(size*.08)))
            else: d.text((x,base),t[0],font=b if t[1] else a,fill=acc if t[1] else col,anchor='ls')
            x+=wd(t)+sp
        out.append((np.array(im),len(ln)))
    return out,h
def tx(L): return [l for l,_ in L[0]],L[1]
def rgba_rot(a,deg):
    im=Image.fromarray(a).rotate(deg,expand=True,resample=Image.BICUBIC);return np.array(im)
PAL=[[(214,120,96),(120,150,120),(236,200,170),(90,110,140),(200,160,190)],[(60,110,96),(230,190,150),(168,84,52),(240,220,200),(110,90,120)],
     [(200,150,110),(160,180,200),(240,210,190),(120,80,90),(90,130,120)],[(150,110,160),(240,180,150),(100,140,170),(230,220,200),(190,90,80)],
     [(110,140,90),(220,200,150),(180,110,90),(250,235,215),(80,90,80)]]
# ---------- фоны ----------
def blob_bg(seed):
    r=np.random.default_rng(seed);p=PAL[seed%len(PAL)];b=np.zeros((H+300,W+300,3),np.float32);b[:]=p[3]
    for k in range(16): cv2.circle(b,(int(r.integers(0,W+300)),int(r.integers(0,H+300))),int(r.integers(160,460)),p[k%5],-1)
    b=cv2.GaussianBlur(b,(0,0),110);b+=r.normal(0,3.5,b.shape[:2])[...,None];return b.clip(0,255).astype(np.uint8)
class Media:
    """фото (jpg/png) или видео (mp4/mov) Нади: заполняет кадр, лёгкий наезд, чуть затемнено"""
    def __init__(s,path,dur):
        s.p=path;s.v=path.lower().endswith(('.mp4','.mov'));s.dur=dur
        if s.v:
            c=cv2.VideoCapture(path);s.fr=[]
            while True:
                ok,f=c.read()
                if not ok: break
                s.fr.append(f)
            s.fps=c.get(cv2.CAP_PROP_FPS) or 30;assert s.fr,('не читается видео',path)
        else: s.im=load(path)
    def cover(s,im,z):
        h,w=im.shape[:2];k=max(W/w,H/h)*z;im=cv2.resize(im,(int(w*k)+1,int(h*k)+1),interpolation=cv2.INTER_AREA);y=(im.shape[0]-H)//2;x=(im.shape[1]-W)//2
        return im[y:y+H,x:x+W]
    def get(s,t):
        if s.v: f=cv2.cvtColor(s.fr[min(len(s.fr)-1,int(t*s.fps))%len(s.fr)],cv2.COLOR_BGR2RGB);z=1.0
        else: f=s.im;z=1.0+.08*t/s.dur
        o=s.cover(f,z).astype(np.float32)*.82;return o.astype(np.uint8)
def paper(seed):
    r=np.random.default_rng(seed);tint=[(238,228,210),(232,226,220),(228,232,226),(240,226,222)][seed%4]
    a=np.full((H,W,3),tint,np.float32);a+=r.normal(0,6,(H,W,1));a+=cv2.GaussianBlur(r.normal(0,30,(H//8,W//8)).astype(np.float32),(0,0),6)[...,None].repeat(8,0).repeat(8,1)[:H,:W]*.4
    return a.clip(0,255).astype(np.uint8)
# ---------- стили ----------
INK2=(34,44,74);BIGBG=[(24,74,62),(168,84,52),(43,38,52),(243,235,224),(92,58,72)]
def prep(v):
    st=v['style'];seed=v.get('seed',abs(hash(v['name']))%997);v['_seed']=seed;bs=v['beats'];n=len(bs)
    for k,b in enumerate(bs):
        last=k==n-1;b['_last']=last
        if st in('story','photo'):
            b['_L']=lines(b['text'],72 if not last else 62,INK,TERRA,880)
            assert len(b['_L'][0])<=(5 if not last else 6),('слишком длинно',b['text'])
            if b.get('head'): b['_H']=lines(b['head'],46,WHITE,PEACH,860,'interS')
            if last: b['_C']=lines(CTA,44,WHITE,WHITE,880,'interS')
        elif st=='note':
            b['_sz']=96 if not last else 86;b['_L']=lines(b['text'],b['_sz'],INK2,TERRA,730,'cav','cavB',lh=1.18)
            assert len(b['_L'][0])<=6,('слишком длинно',b['text'])
            if b.get('head'): b['_H']=lines(b['head'],48,GREEN,TERRA,900,'interS')
            if last: b['_C']=lines(CTA,46,GREEN,GREEN,900,'interS')
        else:
            bg=BIGBG[(seed+k)%len(BIGBG)];b['_bg']=bg;col=INK if bg==(243,235,224) else CREAM;acc=TERRA if bg==(243,235,224) else PEACH
            if k==0 and v.get('rubric'):
                b['_R']=lines(v['rubric'],112,col,acc,920,'unb',lh=1.12);b['_N']=lines(f"#{v.get('num',1)}",190,acc,acc,600,'unb')
                b['_L']=lines(b['text'],74,col,acc,920,'play','lora',lh=1.22)
            else: b['_L']=lines(b['text'],96 if not last else 80,col,acc,920,'play','lora',lh=1.22)
            assert len(b['_L'][0])<=6,('слишком длинно',b['text'])
            if last: b['_C']=lines(CTA,46,col,col,900,'interS')
def plate_stack(fr,L,cy,t,bg,pad=30,r=20,stagger=.22,cx=W/2,a=1):
    ls,lh=L;hh=lh+18;y=cy-hh*len(ls)/2
    for i,(l,_) in enumerate(ls):
        p=ease((t-i*stagger)/.28)
        if p<=0: continue
        w=l.shape[1]-24+2*pad;pl=rrect(int(w),hh,r,bg,255,0);sc=.9+.1*p
        if sc<1: pl=cv2.resize(pl,(int(pl.shape[1]*sc),int(pl.shape[0]*sc)));
        paste(fr,pl,cx-pl.shape[1]/2,y+i*(hh-4)+(hh-pl.shape[0])/2,p*a)
        paste(fr,l,cx-l.shape[1]/2,y+i*(hh-4)+(hh-l.shape[0])/2+2,p*a)
    return y+len(ls)*(hh-4)
def scene_story(v,b,t,T,bg):
    if v['style']=='photo': fr=v['_M'].get(T).copy()
    else:
        dx=int(150+120*math.sin(T*.35+v['_seed']));dy=int(150+120*math.cos(T*.28));fr=bg[dy:dy+H,dx:dx+W].copy()
    cy=v.get('cy',760 if v['style']=='story' else 620)
    n=len(b['_L'][0]);top=cy-(b['_L'][1]+14)*n/2
    if '_H' in b: plate_stack(fr,b['_H'],top-70,t,TERRA,r=16)
    end=plate_stack(fr,b['_L'],cy,t-.15,WHITE)
    if '_C' in b: plate_stack(fr,b['_C'],end+90,t-.9,GREEN,r=18)
    return fr
def note_card(b,t,seed):
    cw,chh=900,800;c=Image.new('RGBA',(cw,chh),(255,251,240,255));d=ImageDraw.Draw(c)
    for y in range(170,chh-20,110): d.line((40,y,cw-40,y),fill=(196,214,230),width=3)
    d.line((96,0,96,chh),fill=(232,172,160),width=3);a=np.array(c)
    ls,lh=b['_L'];sz=b['_sz']
    for i,(l,k) in enumerate(ls):
        p=min(1,max(0,(t-.1)/.8*len(ls)-i))  # построчное «письмо», всё за 0.8 с
        if p<=0: break
        w=int(l.shape[1]*p);ll=l.copy();ll[:,w:,3]=0
        y=170+i*110-int(12+.98*sz)-6;q=a[y:y+ll.shape[0],118:118+ll.shape[1]];al=ll[:q.shape[0],:q.shape[1],3:4]/255.;q[...,:3]=(q[...,:3]*(1-al)+ll[:q.shape[0],:q.shape[1],:3]*al).astype(np.uint8)
    return a
def scene_note(v,b,t,T,bg,k):
    fr=bg.copy();seed=v['_seed'];ang=[-2.5,2,-1.5,3][(seed+k)%4]
    if '_H' in b: text(fr,tx(b['_H']),380,t+1,True)
    s=ease(t/.35);card=rgba_rot(note_card(b,t,seed),ang)
    sh=np.zeros_like(card);sh[...,3]=(cv2.GaussianBlur(card[...,3],(0,0),16)*.3).astype(np.uint8)
    x=(W-card.shape[1])/2+(1-s)*(W*.9)*(1 if k%2 else -1);y=470
    paste(fr,sh,x+14,y+22);paste(fr,card,x,y)
    if '_C' in b: text(fr,tx(b['_C']),1440,t-.9)
    return fr
def kin(fr,L,y,t,x0=80,dt=.09):
    ls,lh=L;wi=0
    for i,(l,k) in enumerate(ls):
        p=ease((t-wi*dt)/.3);wi+=k
        if p>0: paste(fr,l,x0-12,y+i*lh-12+(1-p)*40,p)
    return y+len(ls)*lh
def scene_big(v,b,t,T,k):
    fr=np.empty((H,W,3),np.uint8);fr[:]=b['_bg']
    if '_R' in b:
        y=kin(fr,b['_R'],260,t+.6,dt=.05);y=kin(fr,b['_N'],y+10,t+.4);kin(fr,b['_L'],y+60,t-.25)
    else:
        n=len(b['_L'][0])*b['_L'][1];y=kin(fr,b['_L'],(H-n)/2-140,t)
        if '_C' in b: kin(fr,b['_C'],y+90,t-1.0)
    return fr
def run(v,out):
    global CTA; CTA=v.get('cta',CTA0)
    bs=v['beats'];dur=round(sum(b['sec'] for b in bs),2);assert 8<=dur<=11.5,dur
    prep(v);st=v['style']
    bg=blob_bg(v['_seed']) if st=='story' else paper(v['_seed']) if st=='note' else None
    if st=='photo': v['_M']=Media(f"{D}/my/{v['bg']}",dur)
    o=Out(f"{out}/{v['name']}.mp4",dur,v['music']);n=0;acc=0;prev=None
    def sc(k,t,T):
        b=bs[k]
        return scene_story(v,b,t,T,bg) if st in('story','photo') else scene_note(v,b,t,T,bg,k) if st=='note' else scene_big(v,b,t,T,k)
    for k,b in enumerate(bs):
        acc+=b['sec'];m=int(round(acc*FPS))-n
        for q in range(m):
            t=q/FPS;fr=sc(k,t+(3 if k==0 else 0),(n+q)/FPS)  # первый экран (обложка) сразу целиком
            if k and q<6 and st=='big':
                y=int(H*(1-io((q+1)/6)));fr=np.ascontiguousarray(np.vstack([prev[:y],fr[y:]]))
            elif k and q<5 and st in('story','photo'):
                a=io((q+1)/5);fr=(prev*(1-a)+fr*a).astype(np.uint8)
            o.w(fr)
        prev=sc(k,b['sec']+3,(n+m)/FPS);n+=m
    o.close()
if __name__=='__main__':
    S=json.load(open(sys.argv[1]));os.makedirs(sys.argv[2],exist_ok=True)
    for v in S:
        if len(sys.argv)<4 or v['name'] in sys.argv[3:]: run(v,sys.argv[2])
