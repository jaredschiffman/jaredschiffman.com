"""Builds index.html from the files in content/.

Run:  python3 tools/build.py

- content/about.json, timeline.json and personal.json hold the text.
- thumbs/ holds small copies of the images for the gallery rows (made here with
  sips and ffmpeg when missing). The popup always shows the full-size file in images/.
- content/videos.json holds each video's player address, size and still image.
  A video that isn't listed yet is looked up on YouTube, Vimeo or Streamable.
  To use a different still, save it in posters/ and set that video's "poster" to it.
"""
import json, os, re, subprocess, urllib.request
from html import escape as e
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
load = lambda name: json.load(open(f'content/{name}.json'))
about, timeline, personal = load('about'), load('timeline'), load('personal')
info = {i['file']: i for i in load('images')['images']}
videos = load('videos') if os.path.exists('content/videos.json') else {}

used_videos = set()
ROW = 150  # height of a gallery row in CSS pixels


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


def rich(text):
    """[words](address) becomes a link; a blank line starts a new paragraph."""
    def link(m):
        out = '' if m[2].startswith('#') else ' target="_blank" rel="noopener"'
        return f'<a href="{m[2]}"{out}>{m[1]}</a>'
    text = re.sub(r'\[([^\]]+)\]\(((?:https?://|#)[^)\s]+)\)', link, e(text, quote=False))
    return ''.join(f'<p>{p.strip()}</p>' for p in text.split('\n\n'))


def thumb(file):
    """A copy twice the row height, or the original when it is already small."""
    if file.endswith('.gif') or (info[file]['height'] <= ROW * 2 and info[file]['bytes'] < 80000):
        return file
    out = 'thumbs/' + os.path.splitext(os.path.basename(file))[0] + '.jpg'
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(file):
        os.makedirs('thumbs', exist_ok=True)
        height = min(ROW * 2, info[file]['height'])
        alpha = 'hasAlpha: yes' in subprocess.run(['sips', '-g', 'hasAlpha', file], capture_output=True, text=True).stdout
        if alpha:  # put transparent images on white
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', file, '-frames:v', '1', '-filter_complex',
                            f'format=rgba,scale=-2:{height}:flags=lanczos,split[a][b];'
                            '[a]drawbox=c=white:t=fill:replace=1[bg];[bg][b]overlay', '-q:v', '3', out], check=True)
        else:
            subprocess.run(['sips', '--resampleHeight', str(height), '-s', 'format', 'jpeg', '-s', 'formatOptions', '80',
                            file, '--out', out], check=True, capture_output=True)
    return out


def video(url):
    if url in videos:
        return videos[url]
    get = lambda a: json.load(urllib.request.urlopen(a + quote(url, safe=''), timeout=30))
    v = {'embed': None, 'poster': None, 'width': None, 'height': None}
    if m := re.search(r'(?:youtu\.be/|youtube\.com/watch\?v=)([\w-]{11})', url):
        d = get('https://www.youtube.com/oembed?format=json&url=')
        wide = d['width'] / d['height'] > 1.5
        v = {'embed': f'https://www.youtube-nocookie.com/embed/{m[1]}?autoplay=1&controls=0&rel=0&iv_load_policy=3&playsinline=1',
             'poster': f'https://i.ytimg.com/vi/{m[1]}/{"maxresdefault" if wide else "hqdefault"}.jpg',
             'width': 1280, 'height': 720 if wide else 960}
    elif m := re.search(r'vimeo\.com/(\d+)', url):
        d = get('https://vimeo.com/api/oembed.json?width=1280&url=')
        v = {'embed': f'https://player.vimeo.com/video/{m[1]}?autoplay=1&dnt=1&transparent=0',
             'poster': re.sub(r'-d_\d+.*', '-d_640', d['thumbnail_url']),
             'width': d['width'], 'height': d['height']}
    elif m := re.search(r'streamable\.com/(\w+)', url):
        d = get('https://api.streamable.com/oembed.json?url=')  # its still image expires, so none is kept
        v.update(embed=f'https://streamable.com/e/{m[1]}?autoplay=1', width=d['width'], height=d['height'])
    videos[url] = v
    return v


def gallery(project):
    name, items = e(project['name']), []
    clips = project.get('video') or []  # one address, or a list of them
    clips = [clips] if isinstance(clips, str) else clips
    for n, url in enumerate(clips, 1):
        used_videos.add(url)
        v, first = video(url), project['images'][0]
        which = f', video {n} of {len(clips)}' if len(clips) > 1 else ''
        w = v['width'] or info[first]['width']
        h = v['height'] or info[first]['height']
        embed = f' data-embed="{e(v["embed"])}"' if v['embed'] else ''
        items.append(
            f'<li><a class="video" href="{e(url)}" data-w="{w}" data-h="{h}"{embed} aria-label="Play video: {name}{which}">'
            f'<img src="{e(v["poster"] or quote(thumb(first)))}" width="{round(w / h * ROW)}" height="{ROW}" alt="" loading="lazy"></a></li>')
    total = len(project['images'])
    for n, file in enumerate(project['images'], 1):
        w, h = info[file]['width'], info[file]['height']
        items.append(
            f'<li><a href="{quote(file)}" data-w="{w}" data-h="{h}" aria-label="{name}, image {n} of {total}">'
            f'<img src="{quote(thumb(file))}" width="{round(w / h * ROW)}" height="{ROW}" alt="" loading="lazy"></a></li>')
    row = 'row outlined' if project.get('outline') else 'row'  # for images whose edges blend into the page
    return (f'<div class="gallery"><ul class="{row}">' + ''.join(items) + '</ul>'
            '<button class="scroll prev" type="button" aria-label="Scroll back" hidden></button>'
            '<button class="scroll next" type="button" aria-label="Scroll forward" hidden></button></div>')


def section(s):
    out = [f'<section id="{slug(s["name"])}">\n<header class="intro"><h2>{e(s["name"])}</h2><div class="text">{rich(s["description"])}</div></header>']
    for p in s['projects']:
        kind = f' · {p["type"].capitalize()}' if p.get('type') else ''
        out.append(f'<article id="{slug(p["name"])}" data-name="{e(p["name"])}">\n<header><h3>{e(p["name"])}</h3><p class="year">{e(p["year"].replace("-", "–"))}{kind}</p></header>\n'
                   f'<div class="text">{rich(p["description"])}</div>\n{gallery(p)}\n</article>')
    return '\n'.join(out) + '\n</section>'


names = [s['name'] for s in timeline['sections']] + [personal['name']]
links = ''.join(f'<a href="#{slug(n)}">{e(n)}</a>' for n in names)
summary = e(re.split(r'(?<=\.) ', about['bio'])[0])
photo = quote(about['photo'])

page = f'''<!DOCTYPE html>
<!-- Generated by tools/build.py from the files in content/. Edit those, not this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(about["name"])}</title>
<meta name="description" content="{summary}">
<meta property="og:title" content="{e(about["name"])}">
<meta property="og:description" content="{summary}">
<meta property="og:image" content="https://www.jaredschiffman.com/{photo}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Albert+Sans:wght@400..700&amp;display=swap">
<link rel="stylesheet" href="style.css">
<script src="script.js" defer></script>
</head>
<body>
<nav class="bar" aria-label="Sections" inert><a class="home" href="#top">{e(about["name"])}</a><div>{links}</div></nav>
<main id="top">
<div class="hero">
<img class="photo" src="{photo}" width="{info[about["photo"]]["width"]}" height="{info[about["photo"]]["height"]}" alt="{e(about["name"])}">
<div class="bio"><h1>{e(about["name"])}</h1>{rich(about["bio"])}{rich(about["contact"])}</div>
</div>
<nav class="tiles" aria-label="Sections">{links}</nav>
{chr(10).join(section(s) for s in timeline["sections"])}
<section id="{slug(personal["name"])}">
<header class="intro"><h2>{e(personal["name"])}</h2><div class="text">{rich(personal["description"])}</div></header>
<ul class="personal">{"".join(f"<li>{rich(i)}</li>" for i in personal["items"])}</ul>
</section>
<footer><p>{e(about["closing"])} <span>{e(about["thanks"])}</span></p></footer>
</main>
<dialog class="popup" aria-label="Gallery">
<div class="stage"></div>
<p class="caption"><span class="name"></span> <span class="count"></span></p>
<button class="close" type="button" aria-label="Close"></button>
<button class="prev" type="button" aria-label="Previous"></button>
<button class="next" type="button" aria-label="Next"></button>
</dialog>
</body>
</html>
'''
open('index.html', 'w').write(page)
json.dump({u: v for u, v in videos.items() if u in used_videos}, open('content/videos.json', 'w'), indent=2)
used = [i for s in timeline['sections'] for p in s['projects'] for i in p['images']]
print(f'index.html: {sum(len(s["projects"]) for s in timeline["sections"])} projects, {len(used)} images, {page.count("class=" + chr(34) + "video")} videos')
