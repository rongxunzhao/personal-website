from pathlib import Path
import re,shutil,subprocess,datetime,math,yaml,html,email.utils
from xml.etree import ElementTree as ET
out=Path('_site')
if out.exists(): shutil.rmtree(out)
shutil.copytree('images',out/'images')
url='https://rongxunzhao.com/'
tpl=Path('layout.html').read_text()
esc=html.escape
def meta(path,desc):
 return f'<link rel="canonical" href="{url}{path}"><meta name="description" content="{esc(desc)}">'
posts=[]
for f in sorted(Path('articles').glob('*.md')):
 slug=f.stem
 if not re.fullmatch('[a-z0-9-]+',slug): raise ValueError(f'Use lowercase letters, digits and hyphens: {f}')
 _,front,body=f.read_text().split('---\n',2)
 data=yaml.safe_load(front)
 if data.get('draft'):continue
 day=str(data.get('date') or '')
 if day:datetime.date.fromisoformat(day)
 elif slug not in ['ai-engineering','global-leadership','b2b-search']:raise ValueError(f'Missing date in {f}')
 title,cat=data['title'],data['category']
 article=subprocess.check_output(['pandoc','-f','gfm-raw_html','-t','html5','--wrap=none'],input=body,text=True)
 desc=str(data.get('description') or ' '.join(html.unescape(re.sub('<[^>]+>',' ',article)).split())[:155])
 mins=max(1,math.ceil((len(body.split())+len(re.findall('[一-鿿]',body))*.5)/220))
 info=' · '.join(filter(None,[cat,day,f'{mins} min read']))
 posts.append((day,slug,title,info,article,desc))
posts.sort(key=lambda x:x[0],reverse=True)
root=ET.Element('rss',version='2.0')
channel=ET.SubElement(root,'channel')
def add(el,**kw):
 for k,v in kw.items():ET.SubElement(el,k).text=v
add(channel,title='Jeremy Zhao',link=url,description='Engineering, leadership and marketplaces')
links=''
for day,slug,title,info,article,desc in posts:
 path='articles/'+slug+'/'
 links+=f'<a class="post" href="{path}"><span>↗</span><small>{esc(info)}</small>{esc(title)}</a>'
 page=tpl[:tpl.index('<main')].replace('href=#','href=/#').replace('Jeremy Zhao — Engineering leadership & photography',esc(title)+' | Jeremy Zhao').replace('{{META}}',meta(path,desc))
 page+=f'<section><article><a href="/#writing">← All essays</a><h1>{esc(title)}</h1><small>{esc(info)}</small>{article}<hr><a href="/#writing">← All essays</a> · <a href="/feed.xml">RSS</a></article></section></html>'
 (out/path).mkdir(parents=True)
 (out/path/'index.html').write_text(page)
 item=ET.SubElement(channel,'item')
 add(item,title=title,link=url+path,guid=url+path,description=desc)
 if day:add(item,pubDate=email.utils.format_datetime(datetime.datetime.fromisoformat(day).replace(tzinfo=datetime.timezone.utc),usegmt=True))
ET.ElementTree(root).write(out/'feed.xml',encoding='utf-8',xml_declaration=True)

# Albums are discovered from photography/country/city, with optional metadata.
albums=[]
gallery_paths=[]
for folder in sorted(Path('photography').glob('*/*')):
    if not folder.is_dir(): continue
    photos=sorted(f.name for f in folder.iterdir() if f.is_file() and f.suffix.lower() in {'.webp','.jpg','.jpeg','.png','.avif'})
    if not photos: continue
    country,city=folder.parts[-2:]
    if not all(re.fullmatch('[a-z0-9-]+',s) for s in (country,city)):
        raise ValueError(f'Use lowercase letters, digits and hyphens for folder names: {folder}')
    config=folder/'album.yml'
    a=(yaml.safe_load(config.read_text()) or {}) if config.exists() else {}
    if a.get('draft'): continue
    for key,slug in [('country',country),('city',city)]:
        a.setdefault(key,slug.replace('-',' ').title())
    a.setdefault('title',a['city'])
    cover=a.get('cover')
    if cover in photos:
        photos.remove(cover)
        photos.insert(0,cover)
    a.update(path=folder.as_posix()+'/',group=country,photos=photos)
    albums.append(a)
    (out/folder).mkdir(parents=True,exist_ok=True)
    for name in photos: shutil.copyfile(folder/name,out/folder/name)

from urllib.parse import quote
albums.sort(key=lambda a:str(a.get('date','')),reverse=True)
albums.sort(key=lambda a:int(a.get('order',999)))
countries={a['group']:a['country'] for a in albums}
def label(a,n):
    return esc(str((a.get('captions') or {}).get(n) or a['city']))
def card(a):
    n=a['photos'][0]
    count=len(a['photos'])
    return (f'<a class="card" href="/{a["path"]}"><img loading="lazy" src="/{a["path"]}{quote(n)}" alt="{label(a,n)}">'
            f'<small>{esc(a["city"])} · {count:02} photograph{"s" if count!=1 else ""}</small>{esc(a["title"])} ↗</a>')
def gallery(path,title,body,viewer=False):
    pre=tpl[:tpl.index('<main')].replace('href=#','href=/#').replace('Jeremy Zhao — Engineering leadership & photography',esc(title)+' | Jeremy Zhao').replace('{{META}}',meta(path,title+' · Photography by Jeremy Zhao'))
    end=tpl[tpl.index('<footer>'):tpl.index('<dialog')]
    if viewer: end+=tpl[tpl.index('<dialog'):]
    else: end+='</html>'
    (out/path).mkdir(exist_ok=True,parents=True)
    (out/path/'index.html').write_text(pre+'<section>'+body+'</section>'+end)
    gallery_paths.append(path)

for key in ['',*sorted(countries)]:
    group=[a for a in albums if not key or a['group']==key]
    title=countries.get(key,'Through my lens')
    path='photography/'+(key+'/' if key else '')
    buttons=''
    for k in ['',*sorted(countries)]:
        active='active' if k==key else ''
        target='/photography/'+(k+'/' if k else '')
        buttons+=f'<a class="{active}" href="{target}">{esc(countries.get(k,"All"))}</a>'
    stats=f'{len(countries)} countries · ' if not key else ''
    stats+=f'{len(group)} cities · {sum(len(a["photos"]) for a in group)} photographs'
    if len(group)==1: stats=stats.replace('1 cities','1 city')
    gallery(path,title,f'<small>Photography</small><h1 class="album">{esc(title)}</h1>{stats}<div class="filters">{buttons}</div><div class="grid">'+''.join(map(card,group))+'</div>')
for a in albums:
    shots=''
    for i,n in enumerate(a['photos']):
        shots+=f'<button class="shot" onclick="show({i})"><img loading="lazy" src="{quote(n)}" alt="{label(a,n)}"><small>{i+1:02} · {label(a,n)}</small></button>'
    body=f'<a href="/photography/">← All photography</a> &nbsp; / &nbsp; <a href="/photography/{a["group"]}/">{esc(a["country"])}</a><h1 class="album">{esc(a["title"])}</h1><small>{esc(a["city"])} · {len(a["photos"])} {"photo" if len(a["photos"])==1 else "photos"}</small><p>{esc(a.get("description",""))}</p><div id="photos" class="grid">{shots}</div>'
    gallery(a['path'],a['city']+' · '+a['title'],body,True)
featured=[a for a in albums if a.get('featured')]
tpl=tpl.replace('{{FEATURED}}',''.join(map(card,featured[:4] or albums[:4])))
tpl=tpl[:tpl.index('<dialog')]+'</html>'
(out/'index.html').write_text(tpl.replace('{{META}}',meta('','Jeremy Zhao, CTO at Visable in Hamburg. Essays on engineering leadership, AI and B2B search, plus travel photography.')).replace('{{POSTS}}',links+'<p><a href="feed.xml">Subscribe via RSS ↗</a></p>'))
(out/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+url+p+'</loc></url>' for p in ['']+gallery_paths+['articles/'+x[1]+'/' for x in posts])+'</urlset>')
