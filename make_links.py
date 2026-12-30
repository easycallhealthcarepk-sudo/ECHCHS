"""Builds m/<id>.html + photo for every medicine, so shared links show a preview."""
import base64, html, json, os, re, shutil, urllib.request

src = ''.join(open(f, encoding='utf-8').read() for f in ('supabase-config.js', 'index.html') if os.path.exists(f))
url = re.search(r'https://\w+\.supabase\.co', src)[0]
key = re.search(r'sb_publishable_[\w-]+|eyJ[\w-]+\.[\w-]+\.[\w-]+', src)[0]
repo_owner, repo = os.environ['GITHUB_REPOSITORY'].split('/')
site = f'https://{repo_owner}.github.io/' + ('' if repo.endswith('.github.io') else repo + '/')

rows, start = [], 0
while True:
    req = urllib.request.Request(f'{url}/rest/v1/pharmacy?kind=eq.med&order=id.asc&limit=200&offset={start}',
                                 headers={'apikey': key})
    part = json.load(urllib.request.urlopen(req, timeout=60))
    rows += part
    if len(part) < 200:
        break
    start += 200
if not rows:
    raise SystemExit('No medicines received; keeping old files')

def en(v):
    if isinstance(v, dict):
        v = v.get('en', '')
    return str(v or '').split('|')[0].strip()

shutil.rmtree('m', ignore_errors=True)
os.makedirs('m')
for r in rows:
    d, i = r['data'], r['id']
    if d.get('hide'):
        continue
    title = html.escape(f"{en(d.get('name'))} {en(d.get('str'))} - Rs. {d.get('price', '')}")
    info = [en(d.get('co')), en(d.get('pack')), en(d.get('detail'))]
    desc = html.escape(' | '.join(x for x in info if x))
    pic = ''
    got = re.match(r'data:image/(\w+);base64,(.+)', (d.get('imgs') or [''])[0])
    if got:
        name = f'{i}.{got[1]}'
        open('m/' + name, 'wb').write(base64.b64decode(got[2]))
        pic = f'<meta property="og:image" content="{site}m/{name}">'
    elif (d.get('imgs') or [''])[0].startswith('http'):
        pic = f'<meta property="og:image" content="{html.escape(d["imgs"][0])}">'
    open(f'm/{i}.html', 'w', encoding='utf-8').write(
        f'<!doctype html><meta charset="utf-8"><title>{title}</title>'
        f'<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">'
        f'<meta property="og:url" content="{site}m/{i}.html">{pic}'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<script>location.replace("../#pharmacy?medicine={i}")</script>')
print(len(rows), 'medicines processed')
