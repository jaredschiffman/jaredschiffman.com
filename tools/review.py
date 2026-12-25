import json,os
from html import escape as e
from urllib.parse import quote
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"; T=json.load(open(R+'content/timeline.json')); M={i['file']:i for i in json.load(open(R+'content/images.json'))['images']}
import re
A=json.load(open(R+'content/about.json')); P=json.load(open(R+'content/personal.json'))
md=lambda t:re.sub(r'\[([^\]]+)\]\((#[a-z0-9-]+)\)',r'<a href="\2">\1</a>',ext(t))
ext=lambda t:re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)',r'<a href="\2" target="_blank" rel="noopener">\1</a>',e(t))
paras=lambda t,c='':''.join(f'<p class="{c}">{md(x)}</p>' if c else f'<p>{md(x)}</p>' for x in t.split('\n\n'))
pid=lambda n:re.sub(r'[^a-z0-9]+','-',n.lower()).strip('-')
sid=lambda n:n.lower().replace(' ','-'); o=[]
o.append('''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Timeline review</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;color:#222;background:#fff;max-width:1200px;margin:0 auto;padding:24px}
nav{position:sticky;top:0;background:#fff;padding:12px 0;border-bottom:1px solid #ccc}
nav a{margin-right:20px}
section,article{scroll-margin-top:60px}
h2{margin-top:56px;font-size:28px}
article{border-top:1px solid #ccc;padding:20px 0}
h3{margin:0;font-size:19px}
p{max-width:720px;margin:6px 0}
.intro{font-size:18px;margin-bottom:24px}
.meta{color:#666;font-size:14px}
.images{display:flex;flex-wrap:wrap;gap:12px;margin-top:12px}
figure{margin:0;width:220px}
img{display:block;width:220px;height:150px;object-fit:contain;background:#eee}
img.bio{width:240px;height:240px;margin-bottom:20px}
figcaption{font-size:11px;line-height:1.35;color:#666;overflow-wrap:anywhere;margin-top:3px}
</style></head><body>
<h1>'''+e(A['name'])+'</h1>'+f'<a href="{A["photo"]}" target="_blank"><img class="bio" src="{A["photo"]}" alt="{e(A["name"])}"></a>'+paras(A['bio'],'intro')+paras(A['contact'],'intro')+'<nav>'+''.join(f'<a href="#{sid(s["name"])}">{e(s["name"])} ({len(s["projects"])})</a>' for s in T['sections'])+f'<a href="#{sid(P["name"])}">{e(P["name"])}</a></nav>')
for s in T['sections']:
    o.append(f'<section id="{sid(s["name"])}"><h2>{e(s["name"])}</h2>{paras(s.get("description",""),"intro")}')
    for n,p in enumerate(s['projects'],1):
        t=f' · {p["type"]}' if p.get('type') else ''
        a=lambda u:f'<a href="{e(u)}" target="_blank" rel="noopener">{e(u)}</a>'
        k=len(p['images'])
        o.append(f'<article id="{pid(p["name"])}"><h3>{n}. {e(p["name"])}</h3><div class="meta">{e(p["year"].replace("-","–"))}{t} · {k} image{"s"*(k!=1)}</div>{paras(p["description"])}<div class="meta">Video: {" · ".join(a(v) for v in ([p["video"]] if isinstance(p["video"],str) else p["video"])) if p.get("video") else "none"}</div>')
        if p.get('link'): o.append(f'<div class="meta">Link: {a(p["link"])}</div>')
        o.append('<div class="images">')
        for i in p['images']:
            m=M[i]; q=quote(i); o.append(f'<figure><a href="{q}" target="_blank"><img src="{q}" alt="{e(p["name"])}" loading="lazy"></a><figcaption>{e(i[7:])}<br>{m["width"]} × {m["height"]}</figcaption></figure>')
        o.append('</div></article>')
    o.append('</section>')
o.append(f'<section id="{sid(P["name"])}"><h2>{e(P["name"])}</h2>{paras(P["description"],"intro")}<ul>'+''.join(f'<li>{paras(x)}</li>' for x in P['items'])+'</ul></section>')
o.append('</body></html>'); open(R+'review.html','w').write('\n'.join(o)+'\n')
refs=[i for s in T['sections'] for p in s['projects'] for i in p['images']]
print(sum(len(s['projects']) for s in T['sections']),'entries',len(refs),'images','missing',[i for i in refs if not os.path.exists(R+i)],os.path.getsize(R+'review.html'))
