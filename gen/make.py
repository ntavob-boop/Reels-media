"""python3 make.py spec.json outdir [ИМЯ...]   — сборка вертикальных видео 1080x1920. Описание формата: README.md"""
import json
from eng import *
D=os.path.dirname(os.path.abspath(__file__))
IH=1000;BI={}
def img(n,h):
    if (n,h) not in BI:
        i=load(f'{D}/im/{n}.jpg');BI[n,h]=cv2.resize(i,(int(i.shape[1]*h/i.shape[0]),h),interpolation=cv2.INTER_CUBIC)
    return BI[n,h]
TH={'green':(GREEN,WHITE,PEACH),'terra':(TERRA,WHITE,(255,224,196)),'cream':(CREAM,INK,TERRA)}
CTA='Подробнее в шапке профиля 👆'
def band(n,u,d,h):
    im=img(n,h);mx=im.shape[1]-W;x=mx*(.5+d*(u-.5)*.5);return cv2.warpAffine(im,np.float32([[1,0,-x],[0,1,0]]),(W,h))
def plate(block,bg,padx=44,pady=30,r=34):
    ls,lh=block;w=max(l.shape[1] for l in ls)+2*padx-24;h=lh*len(ls)+2*pady;o=rrect(w,h,r,bg,255,30)
    for i,l in enumerate(ls):
        y=30+pady+i*lh-12;x=30+padx-12;a=l[...,3:]/255.;q=o[y:y+l.shape[0],x:x+l.shape[1]];a=a[:q.shape[0],:q.shape[1]]
        q[...,:3]=(q[...,:3]*(1-a)+l[:q.shape[0],:q.shape[1],:3]*a).astype(np.uint8)
    return o,w,h
def prep(b,k,last):
    """b: text,img,theme,sec, [chat|notes]"""
    bg,col,acc=TH[b['theme']];b['_bg']=bg
    b['_t']=rich(b['text'],62 if last else 80,col,acc,920) if b.get('text') else None
    if b['_t']: assert len(b['_t'][0])<=(5 if last else 4),('слишком длинный текст',b['text'])
    b['_c']=rich(CTA,44,col,acc,900) if last else None
    if 'chat' in b:
        b['_ch']=[(who,*plate(rich(t,60,INK if who=='client' else WHITE,TERRA if who=='client' else PEACH,740,lh=1.26),WHITE if who=='client' else GREEN)) for who,t in b['chat']]
    if 'title' in b: b['_ti']=rich(b['title'],64,INK,TERRA,900)
    if 'notes' in b: b['_n']=[rich(t,66 if j==0 else 60,INK,TERRA,760) for j,t in enumerate(b['notes'])]
def scene(b,t,k,last):
    fr=np.empty((H,W,3),np.uint8);fr[:]=b['_bg'];still=k==0 and t==0;tt=t+(.12 if k==0 else 0)
    if 'chat' in b or 'notes' in b:
        fr[:]=CREAM;ih=760;fr[:ih]=band(b['img'],t/b['sec'],1 if k%2 else -1,ih)
        if 'chat' in b:
            y=900
            if '_ti' in b: text(fr,b['_ti'],880,1 if still else tt,still);y=980
            for j,(who,p,w,h) in enumerate(b['_ch']):
                u=1 if (still and j==0) else ease((tt-j*b.get('gap',.8))/.25)
                if u>0: paste(fr,p,(70 if who=='client' else W-70-w)-30,y-30+(1-u)*40,u)
                y+=h+34
        else:
            n=sum(x[1]*len(x[0])+34 for x in b['_n']);c=rrect(920,n+90,40,WHITE,255,40);paste(fr,c,80-40,660-40);y=660+60
            for j,x in enumerate(b['_n']):
                u=1 if (still and j==0) else ease((tt-j*b.get('gap',.6))/.25)
                if u>0:
                    cv2.circle(fr,(150,int(y+x[1]*.52)),16,TERRA,3,cv2.LINE_AA) if u>.5 and j else None
                    for i,l in enumerate(x[0]): paste(fr,l,(194 if j else 134)-12+(1-u)*30,y+i*x[1]-12,u)
                y+=x[1]*len(x[0])+34
        return fr
    fr[:IH]=band(b['img'],t/b['sec'],1 if k%2 else -1,IH)
    cy=1225 if last else 1265;text(fr,b['_t'],cy,1 if still else tt,still)
    if last: text(fr,b['_c'],cy+b['_t'][1]*len(b['_t'][0])/2+80,t-.35)
    return fr
def run(v,out):
    bs=v['beats'];dur=round(sum(b['sec'] for b in bs),2);assert 8<=dur<=11.5,dur
    for k,b in enumerate(bs): prep(b,k,k==len(bs)-1)
    o=Out(f"{out}/{v['name']}.mp4",dur,v['music']);n=0;acc=0
    for k,b in enumerate(bs):
        last=k==len(bs)-1;acc+=b['sec'];m=int(round(acc*FPS))-n
        for q in range(m):
            fr=scene(b,q/FPS,k,last)
            if k and q<7:
                s=io((q+1)/7)
                if k%2: x=int(W*s);fr=np.hstack([prev[:,x:],fr[:,:x]])
                else: y=int(H*s);fr=np.vstack([prev[y:],fr[:y]])
                fr=np.ascontiguousarray(fr)
            o.w(fr)
        prev=scene(b,b['sec'],k,last);n+=m
    o.close()
if __name__=='__main__':
    S=json.load(open(sys.argv[1]));os.makedirs(sys.argv[2],exist_ok=True)
    for v in S:
        if len(sys.argv)<4 or v['name'] in sys.argv[3:]: run(v,sys.argv[2])
