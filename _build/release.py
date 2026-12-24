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
import datetime, io, json, os, re, subprocess, sys, urllib.error, urllib.request, xml.etree.ElementTree as ET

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


def is_public(vid):
    """YouTube oEmbed answers 200 for a public (or unlisted) video and 401/403/404 for a private one.
    True, False, or None when YouTube could not be asked."""
    url = 'https://www.youtube.com/oembed?format=json&url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D' + vid
    try:
        get(url, timeout=20)
        return True
    except urllib.error.HTTPError as x:
        return False if x.code in (400, 401, 403, 404) else None
    except Exception:
        return None


def merge_ids(sched, items, series, on_site=(), reup=None):
    """Fold YouTube ids from WIRE Media into schedule.json. Each item: title (the YouTube title), youtube (id),
    public (UTC publish time), series (the WIRE Media playlist key). Returns the films whose entry changed.
    A re-upload of an episode already on the site is not folded in here: it goes into reup (when given) as
    (schedule entry, new id, title, public) for main() section 3."""
    out = []
    for it in items:
        sid, vid, title = it.get('series'), it.get('youtube'), (it.get('title') or '').strip()
        if sid not in series or not vid or not title:
            continue
        v = {'id': vid, 'title': title}
        if any(e['series'] == sid and e.get('youtube') == vid for e in sched):
            pass
        else:
            # a re-upload (same series, same exact title, new id): an entry not yet released moves to the new id now;
            # one already on the site moves only when the new copy is public (main(), section 2)
            same = [e for e in sched if e['series'] == sid and e.get('youtube') and e.get('title')
                    and norm(e['title']) == norm(title)]
            if any(e['youtube'] in on_site for e in same):
                if reup is not None:
                    reup.append((next(e for e in same if e['youtube'] in on_site), vid, title, it.get('public') or ''))
                continue
            if same:
                e = same[0]
                e.setdefault('replaced', []).append(e['youtube'])
                e['youtube'] = ''
        cand = [e for e in sched if e['series'] == sid and (e.get('youtube') in ('', None, vid)) and score(e | {'youtube': ''}, v)]
        ep = max(cand, key=lambda e: (score(e | {'youtube': ''}, v), -abs((when(e['public']) - when(it.get('public') or e['public'])).total_seconds())), default=None)
        if ep is None:
            film, _, rest = title.partition(':')
            film = film.split('|')[0].strip() or title
            slug = slugify(film) + ('' if sid in ('science', 'history') else '-' + sid)
            while any(e['slug'] == slug for e in sched):
                slug += '-2'
            ep = {'slug': slug, 'series': sid, 'film': film, 'hook': (rest.split('|')[0].strip() or film)[:90],
                  'title': title, 'public': it.get('public') or '', 'youtube': '', 'glow': series[sid].get('glow', '62,107,255')}
            if not ep['public']:
                continue
            sched.append(ep)
        new = {'youtube': vid, 'title': title} | ({'public': it['public']} if it.get('public') else {})
        new['public'] = new.get('public', ep['public']).replace('+00:00', 'Z')
        if any(ep.get(k) != val for k, val in new.items()):
            ep.update(new)
            out.append(ep['film'])
    sched.sort(key=lambda e: e['public'])
    return out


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

    ids = os.environ.get('RELEASE_IDS', '').strip()
    if '--ids' in sys.argv:
        ids = open(sys.argv[sys.argv.index('--ids') + 1]).read()
    reup = []
    synced = merge_ids(sched, json.loads(ids), series, have_vid, reup) if ids else []
    if synced:
        print('youtube ids from WIRE Media for:', ', '.join(synced))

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
    resched = False   # schedule.json changed here (a re-upload took a new id)

    def same_title(e, v):
        return bool(e.get('title')) and norm(e['title']) == norm(v['title'])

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
        if ep.get('youtube') and ep['youtube'] not in have_vid:
            pub = is_public(ep['youtube'])
            if pub is False:
                print('still private on YouTube:', ep['film'], ep['youtube'])
                continue
            # public, or YouTube could not be asked: its publish time has passed, so it is out
            add({k: ep[k] for k in ('slug', 'series', 'film', 'hook', 'glow')} | {'public': ep['public']},
                {'id': ep['youtube'], 'title': ep.get('title', ''), 'published': ep['public']})
            continue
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
        if not sid and not is_short(v):
            # a playlist feed can lag a day or more behind the playlist (Dec 21 2026: the door re-uploads of Doctor
            # Doom, Captain America and Scarlet Witch were in the Origins playlist and the channel feed, not in the
            # playlist feed). A channel-feed video with exactly the title of a scheduled episode already on the site
            # is that episode's re-upload, so it takes that episode's series.
            twin = next((e for e in sched if e.get('youtube') and e['youtube'] != v['id']
                         and e['youtube'] in have_vid and same_title(e, v)), None)
            sid = twin['series'] if twin else None
        if not sid or v['id'] in used or is_short(v):
            continue
        # a re-upload of an episode already on the site: same series and exactly the same YouTube title, new id
        # (a finished episode re-uploaded with a fix, e.g. the Dec 2026 logo fix; the old copy is unlisted). The site
        # entry and its schedule entry move to the new id; go/<old id>/ stays, so old links still play.
        prev = next((e for e in sched if e['series'] == sid and e.get('youtube') and e['youtube'] != v['id']
                     and e['youtube'] in have_vid and same_title(e, v)), None)
        if prev:
            on_site = next((x for x in site['episodes'] if x.get('youtube') == prev['youtube']), None)
            if on_site and images(on_site['slug'], v['id']):
                added.append(f"{on_site['film']} re-upload ({prev['youtube']} -> {v['id']})")
                prev.setdefault('replaced', []).append(prev['youtube'])
                on_site['youtube'] = prev['youtube'] = v['id']
                have_vid.add(v['id']); used.add(v['id'])
                resched = True
            else:
                print('re-upload waits (no thumbnail yet):', v['title'], v['id'])
            continue
        # a scheduled episode that is not due yet but is already public (released early), or one whose first upload
        # was replaced before it went public (same exact title, new id)
        def fit(e):
            s = score(e, v)
            return s or (900 if e.get('youtube') and e['youtube'] != v['id'] and e['youtube'] not in have_vid and same_title(e, v) else 0)
        ep = max((e for e in sched if e['series'] == sid and e['slug'] not in have_slug and fit(e)),
                 key=fit, default=None)
        if ep:
            if ep.get('youtube') and ep['youtube'] != v['id']:
                ep.setdefault('replaced', []).append(ep['youtube'])
                ep['youtube'] = v['id']
                resched = True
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

    # 3) a re-upload of an episode already on the site, named by WIRE Media (the ids input). Section 2 sees a
    # re-upload only while it is in a feed, and the channel feed holds just the latest 15 uploads (Dec 24 2026: the
    # door copies of Scarlet Witch, Thor, Fantastic Four and Magneto had left it before PR 8 ran). The card moves
    # once the new copy's publish time has passed and YouTube answers for it; it never moves back to a replaced id.
    gone = {r for e in sched for r in e.get('replaced', [])}
    for prev, vid, title, pub in reup:
        if vid in have_vid or vid in gone or not prev.get('youtube') or prev['youtube'] == vid:
            continue
        if pub and when(pub) > now:
            continue
        on_site = next((x for x in site['episodes'] if x.get('youtube') == prev['youtube']), None)
        if not on_site:
            continue
        if is_public(vid) is not True:
            print('re-upload not public on YouTube yet:', title, vid)
            continue
        if not images(on_site['slug'], vid):
            print('re-upload waits (no thumbnail yet):', title, vid)
            continue
        added.append(f"{on_site['film']} re-upload ({prev['youtube']} -> {vid})")
        prev.setdefault('replaced', []).append(prev['youtube'])
        on_site['youtube'] = prev['youtube'] = vid
        have_vid.add(vid); used.add(vid); gone.add(vid)
        resched = True

    changed = bool(added or synced) and not CHECK
    if CHECK:
        print('would add:', '; '.join(added) or 'nothing')
        probe = [e for e in sched if e.get('youtube')][:2] + [{'film': 'channel trailer', 'youtube': site.get('trailer', {}).get('youtube', '')}]
        for e in probe:
            if e['youtube']:
                print(f"probe: {e['film']} {e['youtube']} public={is_public(e['youtube'])} thumbnail={images('probe', e['youtube'])}")
    elif changed and not added:
        json.dump(sched, open(os.path.join(B, 'schedule.json'), 'w'), indent=1, ensure_ascii=False)
        print('schedule updated, nothing new on the site')
    elif changed:
        if synced or resched:
            json.dump(sched, open(os.path.join(B, 'schedule.json'), 'w'), indent=1, ensure_ascii=False)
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
            f.write(f"changed={'true' if changed else 'false'}\nadded={'; '.join(added) or 'youtube ids for ' + ', '.join(synced)}\n")


if __name__ == '__main__':
    main()
