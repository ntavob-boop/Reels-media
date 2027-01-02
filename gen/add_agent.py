"""python3 gen/add_agent.py posts.json — ставит видео про руководство «Твой ИИ агент» (решение Нади от 28.12.2026) в ОТДЕЛЬНЫЕ очереди запуска.
posts.json: [{"name","title","caption","place":"feed"|"trial"}]  caption = 1–3 предложения, концовка A добавляется сама.
feed -> agent_feed_queue.json (лента Instagram), trial -> agent_trial_queue.json (пробные). Все видео идут ещё в agent_youtube_queue.json и agent_tiktok_queue.json.
Эти очереди публикует только задача «Запуск ИИ-агента», и только после старта от Нади."""
import json,re,sys,os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..');os.chdir(R)
A="Я собрала руководство «Твой ИИ агент»: как подключить своего ИИ-агента, который создаёт контент и публикует его в соцсетях. Всё по шагам, со всеми промптами. Оно уже в профиле, первая ссылка, можно забирать 👆"
AY=A.replace("Оно уже в профиле, первая ссылка, можно забирать 👆","Оно уже в профиле канала, первая ссылка, можно забирать 👆")
BAD=re.compile(r'гайд|бонус|подар|окуп|купи|покупай|скидк|деньг|руб|₽|ролик|гарант|уникальн|лучш|—|–|\b\d+ рилз|рилз за час|за час|за полчаса|рилз в месяц|на месяц вперёд|34 секунд',re.I)
def load(f): return json.load(open(f)) if os.path.exists(f) else []
def save(f,q): json.dump(q,open(f,'w'),ensure_ascii=False,indent=1)
QF,QT,QY,QK=(load(f) for f in ('agent_feed_queue.json','agent_trial_queue.json','agent_youtube_queue.json','agent_tiktok_queue.json'))
old={x['name'] for f in ('queue.json','feed_queue.json','youtube_queue.json','tiktok_queue.json','paused_queue.json') for x in load(f)}
names={x['name'] for x in QF+QT+QY}|old;titles={x.get('title') for x in QY+load('youtube_queue.json')}
for p in json.load(open(sys.argv[1])):
    n=p['name'];assert n not in names,('имя уже есть',n);assert p['title'] not in titles,('заголовок уже был',p['title'])
    assert os.path.exists(f'v/{n}.mp4'),('нет видео',n);assert len(p['title'])<=100;assert p['place'] in ('feed','trial')
    m=BAD.search(p['title']+' '+p['caption']);assert not m,('запрещённое слово',m.group(),n)
    u=f'https://ntavob-boop.github.io/Reels-media/v/{n}.mp4';c=p['caption']+'\n\n'+A
    (QF if p['place']=='feed' else QT).append(dict(name=n,url=u,caption=c,posted=False))
    QY.append(dict(name=n,url=u,title=p['title'],description=p['caption']+'\n\n'+AY,posted=False))
    QK.append(dict(name=n,url=u,title=p['title'],caption=c,posted=False));names.add(n);titles.add(p['title'])
for f,q in (('agent_feed_queue.json',QF),('agent_trial_queue.json',QT),('agent_youtube_queue.json',QY),('agent_tiktok_queue.json',QK)): save(f,q)
print('в очередях запуска невышедших: лента',sum(not x['posted'] for x in QF),'пробные',sum(not x['posted'] for x in QT),'youtube',sum(not x['posted'] for x in QY),'tiktok',sum(not x['posted'] for x in QK))
