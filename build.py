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
(out/'index.html').write_text(tpl.replace('{{META}}',meta('','Jeremy Zhao, CTO at Visable in Hamburg. Essays on engineering leadership, AI and B2B search, plus travel photography.')).replace('{{POSTS}}',links+'<p><a href="feed.xml">Subscribe via RSS ↗</a></p>'))
(out/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+url+p+'</loc></url>' for p in ['']+['articles/'+x[1]+'/' for x in posts])+'</urlset>')
