"""python3 gen/add.py posts.json  — проверяет подписи и ставит готовые видео из v/ в очереди.
posts.json: [{"name","title","caption","feed":true|false}]  caption = только первая часть, концовка добавляется сама.
feed true -> лента Instagram, false -> пробные рилз. На YouTube идут все.
В TikTok (tiktok_queue.json) за запуск идёт одно: первое с feed true, если там меньше 30 невышедших.
"agent": true (28.12) -> гайд «Твой ИИ-агент»: концовка A, feed true в ленту, иначе пробные, без YouTube и TikTok.
"course": true (решение Нади от 27.12.2026) -> видео про обучение без воды: концовка подписи C, только пробные (queue.json), без YouTube и TikTok."""
import json,re,sys,os,datetime
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..');os.chdir(R)
E="Я сама работаю с нейросетями и собрала два материала: «Иди к клиенту» — где искать заказчиков и что им писать, и «Не бойся клиента» — как договориться об условиях, правках и сроках и отвечать на возражения. Подробнее — в шапке профиля 👆"
C="""Я уже 6 лет живу в Стамбуле и работаю на удалёнке, и никаких проблем с этим у меня ни разу не возникло. Удалёнка это свобода: можешь сидеть с малышом сколько нужно, спокойно пойти к врачу и ни у кого не отпрашиваться, а можешь вообще уехать к морю и работать оттуда.

Женщине нужны свои деньги, даже если рядом очень хороший муж. Неважно, одна ты или замужем, у тебя всегда должна быть своя подушка безопасности и свои деньги, которые потом можно приумножать. Это независимость и совсем другое настроение: можешь позволить себе и малышу всё, что хочется, сходить в салон красоты или нанять няню, ни у кого не спрашивая. И быть AI-креатором сейчас уникальная возможность всё это получить.

Я записываю обучение без воды: без лишней информации, только пошаговые видеотуториалы, что нажать и куда. Поймёт даже твоя бабушка, а ты тем более. И секрет: на обучении расскажу, как на этом зарабатывать, даже в декрете или параллельно с основной работой.

Начни Новый год с новой жизни. Подпишись, чтобы не пропустить старт 🤍"""
A="""Я Надя, AI-креатор и маркетолог. Мой ИИ-агент в Claude каждый день делает и выкладывает мои рилз: пишет хуки и подписи в моём стиле, монтирует видео из моих фото и музыки и постит по расписанию. Прогрев идёт без перерыва, и продажи с него уже были. А я в это время занимаюсь дочкой, своими делами или просто отдыхаю. Управляю им голосовыми сообщениями.

Скоро выйдет гайд «Твой ИИ-агент»: как настроить такого помощника для своего блога или бизнеса. Он для всех, у кого нет времени на рилз: владельцев бизнеса, блогеров, SMM-менеджеров и мам в декрете. Гайд будет доступным для каждого, а пользы в нём очень много. Подпишись, чтобы не пропустить старт 🤍"""
Y=E.replace("в шапке профиля 👆","по ссылке в профиле канала 👆\nhttps://taplink.cc/idiklientu")
BAD=re.compile(r'гайд|бонус|подар|окуп|купи(?!ть корм|ть хлеб)|покупай|скидк(?!у|а|и|е)|руб|₽|ролик|спокойн|плейбук|шаблон|честно|девочк|гарант|—|–',re.I)
def load(f): return json.load(open(f)) if os.path.exists(f) else []
def save(f,q): json.dump(q,open(f,'w'),ensure_ascii=False,indent=1)
Q,F,YT=load('queue.json'),load('feed_queue.json'),load('youtube_queue.json')
TT=load('tiktok_queue.json')
def add(posts,first=False):
    names={x['name'] for x in Q+F+YT};titles={x.get('title') for x in YT};q=[];f=[];y=[]
    for p in posts:
        n=p['name'];assert n not in names,('имя уже есть',n);assert p['title'] not in titles,('такой заголовок уже был',p['title'])
        assert os.path.exists(f'v/{n}.mp4'),('нет видео',n);assert len(p['title'])<=100
        m=BAD.search(p['title']+' '+p['caption'].replace('гайд «Твой ИИ-агент»','') if p.get('agent') else p['title']+' '+p['caption']);assert not m,('запрещённое слово',m.group(),n)
        u=f'https://ntavob-boop.github.io/Reels-media/v/{n}.mp4'
        if p.get('agent'):
            assert 'AI-креатор' not in p['caption'],('AI-креатор уже есть в концовке',n)
            (f if p.get('feed') else q).append(dict(name=n,url=u,caption=p['caption']+'\n\n'+A,posted=False,agent=True));names.add(n);continue
        if p.get('course'):
            assert 'AI-креатор' not in p['caption'],('AI-креатор уже есть в концовке',n);assert not p.get('feed'),('обучение только в пробные',n)
            q.append(dict(name=n,url=u,caption=p['caption']+'\n\n'+C,posted=False,course=True));names.add(n);continue
        assert p['caption'].count('AI-креатор')==1,('AI-креатор в подписи должен быть ровно один раз',n)
        (f if p.get('feed') else q).append(dict(name=n,url=u,caption=p['caption']+'\n\n'+E,posted=False))
        y.append(dict(name=n,url=u,title=p['title'],description=p['caption']+'\n\n'+Y,posted=False,new=True));names.add(n)
    t=next((p for p in posts if p.get('feed') and not p.get('agent')),None)
    if t and sum(not x['posted'] for x in TT)<30: TT.append(dict(name=t['name'],url=f"https://ntavob-boop.github.io/Reels-media/v/{t['name']}.mp4",title=t['title'],caption=t['caption']+'\n\n'+E,posted=False))
    for L,new in ((Q,q),(F,f),(YT,y)):
        i=next((k for k,x in enumerate(L) if not x['posted']),len(L)) if first else len(L);L[i:i]=new
def clean():
    """убирает из v/ видео, которые вышли везде больше 10 дней назад (кроме тех, откуда берём музыку)"""
    keep=re.compile(r'^(G\d|S[1-5])_');lim=(datetime.datetime.now()-datetime.timedelta(days=10)).isoformat();st={}
    for x in Q+F+YT+TT: st.setdefault(x['name'],[]).append(x['posted'] and x.get('posted_at','9')<lim)
    for n,a in st.items():
        if len(a)>=2 and all(a) and not keep.match(n) and os.path.exists(f'v/{n}.mp4'): os.remove(f'v/{n}.mp4');print('убрано',n)
if __name__=='__main__':
    add(json.load(open(sys.argv[1])),'--first' in sys.argv);clean();save('queue.json',Q);save('feed_queue.json',F);save('youtube_queue.json',YT);save('tiktok_queue.json',TT)
    print('осталось: пробные',sum(not x['posted'] for x in Q),'лента',sum(not x['posted'] for x in F),'youtube',sum(not x['posted'] for x in YT),'tiktok',sum(not x['posted'] for x in TT))
