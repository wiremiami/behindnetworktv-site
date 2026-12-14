"""Adds each episode to behindnetworktv.com once it is public on YouTube, for every series.

Run by the GitHub Action "Release episodes" every 15 minutes (also by hand: python3 _build/release.py,
or python3 _build/release.py --check to only print what it sees and would add, changing nothing).

Where episodes come from:
- The channel's public YouTube feed (latest uploads), and the public feed of each series playlist listed in
  _build/site.json "series" (key "playlist"). Playlist feeds list only public videos.
- _build/schedule.json (optional per episode): slug, series, film, hook, title, public UTC, glow; youtube optional.
  A scheduled episode is added when its time has passed and a public video matches it (exact title, or a title
  starting with the film name; the YouTube id if filled in wins).
- A public video in a series playlist that matches no scheduled episode is added too, with its series taken from
  the playlist and film and hook taken from its title. So a new series needs only its entry in site.json "series"
  (id = its WIRE Media playlist key, name, short, line, playlist, glow); schedule.json entries are optional.
Shorts never go on the site. Each added episode's YouTube thumbnail is copied into assets/img (the site itself loads
nothing from YouTube), it goes first on its series shelf, then index.html and sitemap.xml are rebuilt.
Prints what changed; writes changed=true|false to $GITHUB_OUTPUT when set.
"""
import datetime, io, json, os, re, subprocess, sys, urllib.request, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, '_build')
CHANNEL_ID = 'UCmN1idj4Ix52Buj9hdPWbaQ'
FEED = 'https://www.youtube.com/feeds/videos.xml?'
UA = {'User-Agent': 'behindnetworktv-site-release/2.0'}
NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
CHECK = '--check' in sys.argv


def norm(t):
    return re.sub(r'[^a-z0-9]+', '', (t or '').casefold())


def film_keys(film):
    k = norm(film)
    return {k, k[3:]} if k.startswith('the') and len(k) > 6 else {k}


def slugify(t):
    return re.sub(r'[^a-z0-9]+', '-', t.casefold()).strip('-')[:60] or 'episode'


def get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def parse_feed(data):
    out = []
    root = ET.fromstring(data)
    for e in root.findall('a:entry', NS):
        vid = e.findtext('yt:videoId', default='', namespaces=NS)
        if vid:
            out.append({'id': vid, 'title': e.findtext('a:title', default='', namespaces=NS),
                        'published': e.findtext('a:published', default='', namespaces=NS),
                        'link': (e.find('a:link', NS).get('href', '') if e.find('a:link', NS) is not None else '')})
    return out


def read_feed(query, label):
    try:
        v = parse_feed(get(FEED + query))
        print(f'feed {label}: {len(v)} public videos ({sum(map(is_short, v))} Shorts)', *(f"\n  {x['published'][:16]} {'SHORT ' if is_short(x) else ''}{x['id']} {x['title']}" for x in v) if CHECK else ())
        return v
    except Exception as x:
        print(f'feed {label} not read: {x}')
        return []


def playlist_id(url):
    m = re.search(r'[?&]list=([A-Za-z0-9_-]+)', url or '')
    return m.group(1) if m else ''


def when(s):
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))


def is_short(v):
    """Shorts are listed in YouTube feeds with a /shorts/ link (normal videos link to /watch)."""
    return '/shorts/' in v.get('link', '') or '#short' in v['title'].casefold()


def score(ep, v):
    """How well public video v fits scheduled episode ep: 0 = no match, higher = better."""
    if ep.get('youtube'):
        return 1000 if v['id'] == ep['youtube'] else 0
    if ep.get('title') and norm(v['title']) == norm(ep['title']):
        return 900
    t = norm(v['title'])
    k = max((k for k in film_keys(ep['film']) if t.startswith(k)), key=len, default='')
    return 100 + len(k) if k else 0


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
    if CHECK:
        return True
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
    series = {s['id']: s for s in site['series']}
    have_slug = {e['slug'] for e in site['episodes']}
    have_vid = {e['youtube'] for e in site['episodes'] if e.get('youtube')}
    have_film = {(e['series'], norm(e['film'])) for e in site['episodes']}

    for e in sched:
        if e['series'] not in series:
            print(f"schedule: series '{e['series']}' of {e['film']} is not in site.json series; skipped")

    # what is public: channel uploads, and each series playlist (tells the series of a video)
    public, vid_series = {}, {}
    for v in read_feed('channel_id=' + CHANNEL_ID, 'channel'):
        public[v['id']] = v
    for sid, s in series.items():
        pl = playlist_id(s.get('playlist'))
        if not pl:
            continue
        for v in read_feed('playlist_id=' + pl, sid):
            public.setdefault(v['id'], v)
            vid_series.setdefault(v['id'], sid)
    fresh = [v for v in public.values() if v['id'] not in have_vid]

    added, used = [], set()

    def add(entry, v):
        if not images(entry['slug'], v['id']):
            print('no thumbnail yet:', entry['film'], v['id'])
            return
        site['episodes'].insert(0, entry | {'youtube': v['id'], 'public': entry.get('public') or v['published']})
        have_slug.add(entry['slug']); have_vid.add(v['id']); used.add(v['id'])
        have_film.add((entry['series'], norm(entry['film'])))
        added.append(f"{entry['film']} ({v['id']})")

    # 1) scheduled episodes whose time has passed
    due = [e for e in sched if e['series'] in series and e['slug'] not in have_slug
           and (e['series'], norm(e['film'])) not in have_film and when(e['public']) <= now]
    for ep in sorted(due, key=lambda e: e['public']):
        best, best_s = None, 0
        for v in fresh:
            if v['id'] in used:
                continue
            if vid_series.get(v['id'], ep['series']) != ep['series']:
                continue
            s = score(ep, v)
            if 0 < s < 900:  # film-name match: same series playlist, or within 36 h of the slot, and never a Short
                near = v['published'] and abs((when(v['published']) - when(ep['public'])).total_seconds()) < 36 * 3600
                if vid_series.get(v['id']) != ep['series'] and not near:
                    continue
                if is_short(v):
                    continue
            if s > best_s or (s == best_s and best and v['published'] < best['published']):
                best, best_s = v, s
        if best is None:
            print('not public on YouTube yet:', ep['film'])
            continue
        add({k: ep[k] for k in ('slug', 'series', 'film', 'hook', 'glow')} | {'public': ep['public']}, best)

    # 2) anything else public in a series playlist (new series, or an episode not in schedule.json)
    for v in sorted(fresh, key=lambda v: v['published']):
        sid = vid_series.get(v['id'])
        if not sid or v['id'] in used or is_short(v):
            continue
        # a scheduled episode that is not due yet but is already public (released early)
        ep = max((e for e in sched if e['series'] == sid and e['slug'] not in have_slug and score(e, v)),
                 key=lambda e: score(e, v), default=None)
        if ep:
            add({k: ep[k] for k in ('slug', 'series', 'film', 'hook', 'glow')} | {'public': v['published']}, v)
            continue
        film, _, rest = v['title'].partition(':')
        film = film.split('|')[0].strip() or v['title'].strip()
        hook = (rest.split('|')[0].strip() or film)[:90]
        slug = slugify(film) + ('' if sid in ('science', 'history') else '-' + sid)
        while slug in have_slug:
            slug += '-2'
        add({'slug': slug, 'series': sid, 'film': film, 'hook': hook,
             'glow': series[sid].get('glow', '62,107,255'), 'public': v['published']}, v)

    changed = bool(added) and not CHECK
    if CHECK:
        print('would add:', '; '.join(added) or 'nothing')
    elif changed:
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
