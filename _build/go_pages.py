"""Writes one tracked-link page per episode: go/<YouTube id>/index.html.

A post links to https://behindnetworktv.com/go/<id>/?n=<network>. The page carries the episode's
title and YouTube thumbnail as Open Graph tags, so Threads, Facebook, X and LinkedIn show a proper
card. A visitor's browser goes straight on to the behind-go function, which adds one to the daily
tap count for that episode and network and sends them to the video on YouTube.
Run by the release workflow after release.py; safe to run any time (rewrites only what changed).
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FN = 'https://xlbdalsxqzhkrupqoclm.supabase.co/functions/v1/behind-go'
ID = re.compile(r'^[A-Za-z0-9_-]{11}$')

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><meta name="robots" content="noindex">
<meta name="description" content="{desc}">
<meta property="og:type" content="video.other"><meta property="og:site_name" content="The Behind Network">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="https://behindnetworktv.com/go/{vid}/">
<meta property="og:image" content="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"><meta property="og:image:width" content="1280"><meta property="og:image:height" content="720">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:image" content="https://i.ytimg.com/vi/{vid}/maxresdefault.jpg">
<meta name="theme-color" content="#07090f"><link rel="icon" type="image/png" sizes="32x32" href="/assets/img/icon-32.png">
<style>:root{{color-scheme:dark}}body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#07090f;color:#f3f5fa;font:400 17px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;text-align:center;padding:24px}}a{{color:#9db4ff}}</style>
<script>(function(){{var n=(new URLSearchParams(location.search).get('n')||'web').toLowerCase();if(!/^[a-z]{{1,8}}$/.test(n))n='web';location.replace('{fn}?v={vid}&n='+n);}})();</script>
</head><body><main><p>Opening the episode on YouTube...</p><noscript><p><a href="https://www.youtube.com/watch?v={vid}">Watch on YouTube</a></p></noscript></main></body></html>
"""

def main():
    items = json.load(open(os.path.join(ROOT, '_build', 'schedule.json')))
    site = json.load(open(os.path.join(ROOT, '_build', 'site.json')))
    eps, seen = [], set()
    for e in list(items) + list(site.get('episodes') or []):
        vid = e.get('youtube')
        if not vid or vid in seen:
            continue
        seen.add(vid)
        title = e.get('title') or (f"{e.get('film')}: {e.get('hook')}" if e.get('film') and e.get('hook') else e.get('film'))
        eps.append((vid, title, e.get('hook') or ''))
    tr = site.get('trailer') or {}
    if isinstance(tr, dict) and tr.get('youtube'):
        eps.append((tr['youtube'], 'The Behind Network | Official Channel Trailer', 'The stories behind the films, games and heroes you love.'))
    wrote = 0
    for vid, title, hook in eps:
        if not vid or not ID.match(vid):
            continue
        desc = (hook + ' ' if hook else '') + 'Watch the full episode on YouTube.'
        out = PAGE.format(title=html.escape(title or 'The Behind Network', quote=True), desc=html.escape(desc, quote=True), vid=vid, fn=FN)
        d = os.path.join(ROOT, 'go', vid)
        p = os.path.join(d, 'index.html')
        if os.path.exists(p) and open(p, encoding='utf-8').read() == out:
            continue
        os.makedirs(d, exist_ok=True)
        open(p, 'w', encoding='utf-8').write(out)
        wrote += 1
    print(f'go pages written: {wrote}')

if __name__ == '__main__':
    main()
