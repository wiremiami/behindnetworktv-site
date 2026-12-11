"""Adds each scheduled episode to behindnetworktv.com once it is public on YouTube.

Run by the GitHub Action "Release episodes" every hour (also by hand: python3 _build/release.py).
- _build/schedule.json: every upcoming episode (slug, series, film, hook, title, public UTC, glow; youtube optional).
- An episode is added when its public time has passed AND it is found public in the channel's YouTube
  feed (matched by exact title, or by film name within a day of the scheduled time), or its youtube id is filled in.
- Its YouTube thumbnail is copied into assets/img (so the site itself loads nothing from YouTube),
  it goes first on its series shelf, then index.html and sitemap.xml are rebuilt.
Prints what changed; writes changed=true|false to $GITHUB_OUTPUT when set.
"""
import datetime, io, json, os, re, subprocess, sys, urllib.request, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, '_build')
CHANNEL_ID = 'UCmN1idj4Ix52Buj9hdPWbaQ'
FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=' + CHANNEL_ID
UA = {'User-Agent': 'behindnetworktv-site-release/1.0'}
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}


def norm(t):
    return re.sub(r'[^a-z0-9]+', '', t.casefold())


def get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def parse_feed(data):
    out = []
    root = ET.fromstring(data)
    for e in root.findall('a:entry', NS):
        vid = e.findtext('yt:videoId', default='', namespaces=NS)
        title = e.findtext('a:title', default='', namespaces=NS)
        pub = e.findtext('a:published', default='', namespaces=NS)
        if vid:
            out.append({'id': vid, 'title': title, 'published': pub})
    return out


def when(s):
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))


def match(ep, feed):
    for v in feed:
        if norm(v['title']) == norm(ep['title']):
            return v['id']
    t0 = when(ep['public'])
    for v in feed:
        if not v['published'] or '#short' in v['title'].lower():
            continue
        if norm(v['title']).startswith(norm(ep['film'])) and abs((when(v['published']) - t0).total_seconds()) < 36 * 3600:
            return v['id']
    return ''


def images(slug, vid):
    from PIL import Image
    src = None
    for name in ('maxresdefault', 'sddefault', 'hqdefault'):
        try:
            data = get(f'https://i.ytimg.com/vi/{vid}/{name}.jpg')
        except Exception:
            continue
        im = Image.open(io.BytesIO(data)).convert('RGB')
        if im.width >= 480:
            src = im
            break
    if src is None:
        return False
    # fill 16:9 (hq/sd thumbnails are 4:3 with bars)
    w, h = src.size
    th = round(w * 9 / 16)
    if th < h:
        top = (h - th) // 2
        src = src.crop((0, top, w, top + th))
    img = os.path.join(ROOT, 'assets', 'img')
    big = src.resize((1280, 720), Image.LANCZOS)
    big.save(os.path.join(img, f'{slug}-1280.jpg'), quality=84, optimize=True, progressive=True)
    big.save(os.path.join(img, f'{slug}-1280.webp'), quality=80, method=6)
    big.resize((640, 360), Image.LANCZOS).save(os.path.join(img, f'{slug}-640.webp'), quality=80, method=6)
    return True


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    site = json.load(open(os.path.join(B, 'site.json')))
    sched = json.load(open(os.path.join(B, 'schedule.json')))
    have = {e['slug'] for e in site['episodes']}
    due = [e for e in sched if e['slug'] not in have and when(e['public']) <= now]
    added = []
    if due:
        try:
            feed = parse_feed(get(FEED))
        except Exception as x:
            print('feed not read:', x)
            feed = []
        for ep in sorted(due, key=lambda e: e['public']):
            vid = ep.get('youtube') or match(ep, feed)
            if not vid:
                print('not public on YouTube yet:', ep['film'])
                continue
            if not images(ep['slug'], vid):
                print('no thumbnail yet:', ep['film'], vid)
                continue
            site['episodes'].insert(0, {k: ep[k] for k in ('slug', 'series', 'film', 'hook', 'glow')} | {'youtube': vid, 'public': ep['public']})
            added.append(f"{ep['film']} ({vid})")
    changed = bool(added)
    if changed:
        json.dump(site, open(os.path.join(B, 'site.json'), 'w'), indent=1, ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(B, 'build_dark.py'), os.path.join(B, 'site.json'), os.path.join(ROOT, 'index.html')], check=True)
        sm = os.path.join(ROOT, 'sitemap.xml')
        s = open(sm).read()
        s = re.sub(r'(<loc>https://behindnetworktv.com/</loc><lastmod>)[^<]*', r'\g<1>' + now.strftime('%Y-%m-%d'), s)
        open(sm, 'w').write(s)
        print('added:', '; '.join(added))
    else:
        print('nothing new')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(f"changed={'true' if changed else 'false'}\nadded={'; '.join(added)}\n")


if __name__ == '__main__':
    main()
