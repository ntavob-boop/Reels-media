"""python3 gen/listanie.py КАДРЫ OUT ИМЯ  — листание «Иди к клиенту» как книги (пробные рилз).
КАДРЫ: папка с p1..p9.png (кадры G1_idi_k_klientu_lenta № 82,102,121,142,162,183,203,225,290). Глава о цене не показывается."""
import sys
from eng import *
src,out,name=sys.argv[1:4]
PW,PH=780,1102;X0,Y0=(W-PW)//2,250
def page(i):
    p=load(f'{src}/p{i}.png')[331:1544,111:969].copy()
    b=p[478:].copy();y0,y1=200,460;b[y0:y1]=253   # место старой плашки: условные строки
    for j,y in enumerate(range(y0+4,y1-20,29)): cv2.rectangle(b,(86,y),(86+(670,640,655,390,0,660,630,668,300)[(j+i)%9],y+11),(214,214,214),-1) if (j+i)%9!=4 else None
    p[478:]=cv2.GaussianBlur(b,(0,0),9)
    return cv2.resize(p,(PW,PH),interpolation=cv2.INTER_AREA)
c=load(f'{src}/p9.png')[206:1070,236:844];COVER=cv2.resize(c,(PW,PH),interpolation=cv2.INTER_LANCZOS4)
IT=[(2,'Как рассказать *о себе*'),(3,'Какие работы *показать*'),(4,'Какую идею *предложить*'),(5,'Как написать *в первый раз*'),(7,'Что делать, *когда ответили*'),(8,'*План* на 4 недели')]
PG=[COVER]+[page(i) for i,_ in IT]
from make import plate
HK=plate((sum((rich(q,74,WHITE,PEACH,860)[0] for q in ('AI-креатор,','бренд мечты нашёлся.','*С чего начать?*')),[]),int(74*1.24)),INK,50,34,36)
LB=[plate(rich(t,64,WHITE,PEACH,860),GREEN,48,32,36) for _,t in IT]
bg=np.empty((H,W,3),np.uint8)
g=np.linspace(0,1,H)[:,None,None];bg[:]=(np.array((190,104,68))*(1-g)+np.array((140,66,40))*g).astype(np.uint8)
paste(bg,rrect(PW+14,PH+8,10,(0,0,0),0,60),X0-60,Y0-50)
sh=rrect(PW,PH,10,(60,25,12),255,60);paste(bg,sh,X0-60,Y0-40,.55)
for k in range(5,0,-1): cv2.rectangle(bg,(X0+k*3,Y0+k*2),(X0+PW+k*3,Y0+PH+k*2),(236,228,216) if k%2 else (206,194,178),-1)
def flip(fr,im,u):
    """лист поворачивается вокруг левого края"""
    a=u*math.pi/2*1.02;cw=math.cos(a)
    if cw<=.02: return
    s=math.sin(a);x1=X0+PW*cw/(1-.28*s*.6);dy=95*s
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[PW,0],[PW,PH],[0,PH]]),np.float32([[X0,Y0],[x1,Y0-dy],[x1,Y0+PH+dy],[X0,Y0+PH]]))
    q=(im*(1-.30*s)).astype(np.uint8);w=cv2.warpPerspective(q,M,(W,H),flags=cv2.INTER_AREA);m=cv2.warpPerspective(np.full((PH,PW),255,np.uint8),M,(W,H))
    sm=cv2.GaussianBlur(np.roll(m,26,1),(0,0),22)[...,None]/255.*.32*s
    fr[:]=(fr*(1-sm)).astype(np.uint8);a=m[...,None]/255.;fr[:]=(fr*(1-a)+w*a).astype(np.uint8)
T0,ST,TE=2.0,.94,2.2;FL=.34;DUR=round(T0+ST*len(IT)+TE,2)
e1=rich('Весь путь по шагам *есть в материале*',76,WHITE,PEACH,900);e2=rich('Подробнее в шапке профиля 👆',48,WHITE,PEACH,900)
CC=card(COVER,600);E0=T0+ST*len(IT)
def frame(t):
    fr=bg.copy()
    if t<E0:
        k=0 if t<T0 else int((t-T0)/ST)+1;u=1 if k==0 else (t-T0-(k-1)*ST)/FL
        fr[Y0:Y0+PH,X0:X0+PW]=PG[k]
        if 0<k and u<1: flip(fr,PG[k-1],io(u))
        p,w,h=HK if k==0 else LB[k-1];a=1 if k==0 else ease(u/.75)
        paste(fr,p,(W-w)/2-30,1310-h/2-30+(1-a)*30,a)
        return fr
    d=t-E0;f2=np.empty_like(fr);f2[:]=GREEN;paste(f2,CC,(W-600)/2-40,230-40+(1-ease(d/.4))*60)
    text(f2,e1,1200,d-.05);text(f2,e2,1370,d-.3)
    a=io(d/.2);return (last*(1-a)+f2*a).astype(np.uint8) if a<1 else f2
last=frame(E0-.01)
if __name__=='__main__':
    print('длина',DUR);o=Out(f'{out}/{name}.mp4',DUR,'S1_dorogo')
    for i in range(round(DUR*FPS)): o.w(frame(i/FPS))
    o.close()
