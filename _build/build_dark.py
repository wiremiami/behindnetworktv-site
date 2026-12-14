"""Builds index.html for behindnetworktv.com (v2, dark cinema) from site.json.
Usage: python3 build_dark.py site.json out/index.html
Add an episode = add one entry to site.json "episodes" (slug, series, film, hook, youtube, seconds, glow).
Add a series = add one entry to site.json "series" (id = its WIRE Media playlist key, name, short, line, playlist, glow).
A series gets its shelf, nav link and banner only once it has an episode on the site, so a series can be listed early.
New episodes are added automatically by _build/release.py (GitHub Action "Release episodes") from _build/schedule.json
once each one is public on YouTube; seconds is optional (runtime is hidden when missing).
and its poster images in assets/img/<slug>-640.webp, -1280.webp, -1280.jpg.
"""
import json, sys, html

D = json.load(open(sys.argv[1])); OUT = sys.argv[2]
S = {s['id']: s for s in D['series']}
E = [e for e in D['episodes'] if e['series'] in S]
# series shown on the page: in site.json order, only those with at least one episode
LIVE = [s['id'] for s in D['series'] if any(e['series'] == s['id'] for e in E)]
BANNER_CLS = {'science': 'sci', 'history': 'his'}
esc = html.escape
CH = D['channel']
T = D['trailer']
TURL = ('https://youtu.be/' + T['youtube']) if T.get('youtube') else CH


def mmss(s):
    return f"{s // 60}:{s % 60:02d}" if s else ''


def tile(e):
    s = S[e['series']]
    return f'''<a class="tile reveal" href="https://youtu.be/{e['youtube']}" rel="noopener" style="--glow:{e['glow']}" aria-label="Watch {esc(e['film'])} on YouTube{(', ' + mmss(e.get('seconds'))) if e.get('seconds') else ''}">
  <div class="art"><picture><source srcset="/assets/img/{e['slug']}-640.webp 640w, /assets/img/{e['slug']}-1280.webp 1280w" sizes="(min-width:760px) 420px, 82vw" type="image/webp"><img src="/assets/img/{e['slug']}-1280.jpg" width="1280" height="720" alt="{esc(e['film'])}: {esc(e['hook'])}" loading="lazy"></picture>
  <span class="playb" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg></span></div>
  <div class="cap"><span class="pill {e['series']}" style="--pc:{s.get('glow', '62,107,255')}">{s['short']}</span><span class="rt">{mmss(e.get('seconds'))}</span><span class="go">Watch</span></div>
</a>'''


def shelf(sid):
    s = S[sid]; eps = [e for e in E if e['series'] == sid]
    return f'''<section class="row" id="{sid}" aria-labelledby="{sid}-h">
  <div class="wrap rhead reveal"><h2 id="{sid}-h">{esc(s['name'])}</h2>
    <div class="ctl"><a class="see" href="{s['playlist']}" rel="noopener">See all</a><button class="arr" data-dir="-1" aria-label="Back">&#8249;</button><button class="arr" data-dir="1" aria-label="More">&#8250;</button></div></div>
  <div class="fade"><div class="track">{''.join(tile(e) for e in eps)}</div></div>
</section>'''


def banner(sid):
    s = S[sid]; n = len([e for e in E if e['series'] == sid]); cls = BANNER_CLS.get(sid, 'gen')
    return f'''<a class="banner {cls} reveal" href="{s['playlist']}" rel="noopener" style="--sg:{s.get('glow', '62,107,255')}">
  <span class="count">{n} episode{'s' if n != 1 else ''}</span>
  <h3>{esc(s['name'])}</h3><p>{esc(s['line'])}</p><span class="cta">Watch the series <i>&#8594;</i></span></a>'''


def social(x):
    return f'''<a class="soc reveal" href="{x['url']}" rel="noopener" style="--g:{x['glow']}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{D['icons'][x['id']]}"/></svg><span><b>{x['name']}</b><small>{esc(x['handle'])}</small></span></a>'''


latest = E[0]
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>The Behind Network</title>
<meta name="description" content="Five-minute animated explainers on the real science and history behind the movies. Free on YouTube.">
<link rel="canonical" href="https://behindnetworktv.com/">
<meta name="theme-color" content="#07090f">
<meta name="color-scheme" content="dark">
<meta property="og:type" content="website"><meta property="og:site_name" content="The Behind Network"><meta property="og:title" content="The Behind Network">
<meta property="og:description" content="The real story behind the movie. Five-minute animated explainers, free on YouTube.">
<meta property="og:url" content="https://behindnetworktv.com/"><meta property="og:image" content="https://behindnetworktv.com/assets/img/og-1200x630.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:site" content="@BehindNetworkTV">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/img/icon-32.png"><link rel="apple-touch-icon" href="/assets/img/icon-180.png"><link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/space-grotesk-700.woff2" as="font" type="font/woff2" crossorigin>
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Organization","name":"The Behind Network","url":"https://behindnetworktv.com/","logo":"https://behindnetworktv.com/assets/img/icon-512.png","email":"behindnetworktv@gmail.com","sameAs":{json.dumps([x['url'].split('?')[0] for x in D['socials']])}}}</script>
<style>
@font-face{{font-family:"Space Grotesk";font-weight:700;src:url(/assets/fonts/space-grotesk-700.woff2) format("woff2");font-display:swap}}
:root{{--bg:#07090f;--bg2:#0e1320;--card:#121828;--ink:#f3f5fa;--sub:#9aa3b8;--dim:#6b7489;--line:rgba(255,255,255,.08);--blue:#3e6bff;--blue2:#2b50b8;--max:1180px;
--sans:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif;--disp:"Space Grotesk",var(--sans)}}
*{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%;scroll-behavior:smooth;background:var(--bg)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.5 var(--sans);-webkit-font-smoothing:antialiased;overflow-x:hidden}}
img{{display:block;max-width:100%}}a{{color:inherit;text-decoration:none}}
a,button{{-webkit-tap-highlight-color:transparent;touch-action:manipulation}}
:focus-visible{{outline:2px solid var(--blue);outline-offset:3px;border-radius:8px}}
.wrap{{max-width:var(--max);margin:0 auto;padding:0 max(22px,env(safe-area-inset-right)) 0 max(22px,env(safe-area-inset-left))}}
.skip{{position:absolute;left:-999px;top:8px;background:#fff;color:#000;padding:8px 12px;border-radius:8px;z-index:99}}.skip:focus{{left:8px}}
h1,h2,h3{{font-family:var(--disp);font-weight:700;letter-spacing:-.03em;margin:0}}

/* nav */
.nav{{position:fixed;top:0;left:0;right:0;z-index:40;transition:background .35s,border-color .35s;border-bottom:1px solid transparent;padding-top:env(safe-area-inset-top)}}
.nav.solid{{background:rgba(7,9,15,.72);backdrop-filter:saturate(160%) blur(16px);-webkit-backdrop-filter:saturate(160%) blur(16px);border-color:var(--line)}}
.nav .wrap{{display:flex;align-items:center;height:60px;gap:26px}}
.logo{{display:flex;align-items:center;gap:10px;font-weight:600;font-size:15px;margin-right:auto;min-height:44px}}.logo img{{width:30px;height:30px;border-radius:50%}}
.nav nav{{display:none;gap:24px}}.nav nav a{{font-size:14px;color:var(--sub);min-height:44px;display:inline-flex;align-items:center}}.nav nav a:hover{{color:var(--ink)}}
@media(min-width:820px){{.nav nav{{display:flex}}}}
.nbtn{{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:999px;background:var(--blue);color:#fff;font-size:14px;font-weight:600}}
.prog{{position:absolute;left:0;bottom:-1px;height:2px;width:100%;background:var(--blue);transform-origin:0 50%;transform:scaleX(0);opacity:0;transition:opacity .3s}}.nav.solid .prog{{opacity:1}}

/* hero */
.hero{{position:relative;height:100vh;height:100svh;min-height:600px;max-height:980px;overflow:hidden}}
.stage{{position:absolute;left:0;right:0;top:0;height:72%;will-change:transform,filter;-webkit-mask-image:linear-gradient(#000 70%,transparent);mask-image:linear-gradient(#000 70%,transparent)}}
@media(max-width:699px){{.stage{{height:64%}}}}
.stage img,.stage video{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 22%}}
.stage video{{opacity:0;transition:opacity .8s}}.stage video.on{{opacity:1}}
.tvc{{position:absolute;right:max(16px,env(safe-area-inset-right));bottom:max(16px,env(safe-area-inset-bottom));z-index:3;width:44px;height:44px;border-radius:50%;border:1px solid rgba(255,255,255,.2);background:rgba(7,9,15,.45);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);color:#fff;display:none;align-items:center;justify-content:center;cursor:pointer}}.tvc.on{{display:flex}}.tvc svg{{width:16px;height:16px;fill:currentColor}}
@media(max-width:699px){{.tvc{{bottom:auto;top:72px}}}}
.hero:before,.hero:after{{content:"";position:absolute;left:0;right:0;z-index:1;pointer-events:none}}
.hero:before{{top:0;height:22%;background:linear-gradient(var(--bg),rgba(7,9,15,0))}}
.hero:after{{bottom:0;height:66%;background:linear-gradient(rgba(7,9,15,0),rgba(7,9,15,.78) 50%,var(--bg))}}
.vig{{position:absolute;inset:0;z-index:1;background:radial-gradient(120% 90% at 50% 45%,rgba(7,9,15,0) 55%,rgba(7,9,15,.75) 100%);pointer-events:none}}
.hcopy{{position:absolute;left:0;right:0;bottom:max(56px,env(safe-area-inset-bottom));z-index:2;text-align:center}}
.kick{{display:inline-block;font-size:12px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#c9d6ff;background:rgba(62,107,255,.16);border:1px solid rgba(62,107,255,.35);padding:7px 12px;border-radius:999px;margin:0 0 18px}}
@media(max-width:699px),(max-height:780px){{.kick{{display:none}}}}
.hero h1{{font-size:clamp(42px,7.4vw,92px);line-height:.98;margin:0 auto 16px;max-width:13ch}}
.hero p{{color:var(--sub);font-size:clamp(17px,2vw,21px);margin:0 auto 28px;max-width:32ch}}
.ctas{{display:flex;gap:12px;justify-content:center;flex-wrap:wrap}}
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:9px;min-height:52px;padding:0 26px;border-radius:999px;font-size:17px;font-weight:600;transition:transform .2s,background .2s,box-shadow .2s}}
.btn svg{{width:18px;height:18px;fill:currentColor}}
.btn.p{{background:var(--blue);color:#fff;box-shadow:0 10px 30px rgba(62,107,255,.35)}}
.btn.g{{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.16);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px)}}
@media(hover:hover){{.btn:hover{{transform:translateY(-2px)}}.btn.p:hover{{box-shadow:0 14px 36px rgba(62,107,255,.5)}}.btn.g:hover{{background:rgba(255,255,255,.14)}}}}

/* brand logo loop */
.brand{{padding:28px 0 0}}
.lbox{{position:relative;max-width:980px;margin:0 auto;border-radius:24px;overflow:hidden;aspect-ratio:1600/720;background:#2a44a8;box-shadow:0 0 0 1px rgba(255,255,255,.08),0 30px 80px rgba(62,107,255,.28)}}
.lbox video{{display:block;width:100%;height:100%;object-fit:cover}}
@media(max-width:699px){{.brand{{padding-top:20px}}.lbox{{border-radius:18px}}}}

/* shelves */
.row{{padding:56px 0 6px}}
.rhead{{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-bottom:18px}}
.rhead h2{{font-size:clamp(24px,3vw,32px)}}
.ctl{{display:flex;align-items:center;gap:8px}}
.see{{white-space:nowrap;font-size:14px;color:var(--sub);margin-right:6px;min-height:44px;display:inline-flex;align-items:center}}.see:hover{{color:var(--ink)}}
.arr{{display:none;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:rgba(255,255,255,.05);color:var(--ink);font-size:22px;line-height:1;cursor:pointer;backdrop-filter:blur(10px)}}
.arr:disabled{{opacity:.3;cursor:default}}@media(min-width:760px) and (hover:hover){{.arr{{display:inline-block}}}}
.fade{{-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 90px),transparent);mask-image:linear-gradient(90deg,#000 calc(100% - 90px),transparent)}}
.fade.end{{-webkit-mask-image:none;mask-image:none}}
.track{{display:flex;gap:18px;overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x mandatory;padding:10px max(22px,env(safe-area-inset-right),calc((100vw - var(--max))/2 + 22px)) 28px max(22px,env(safe-area-inset-left),calc((100vw - var(--max))/2 + 22px));scroll-padding-left:max(22px,env(safe-area-inset-left),calc((100vw - var(--max))/2 + 22px));scrollbar-width:none}}
.track::-webkit-scrollbar{{display:none}}
.tile{{position:relative;flex:0 0 min(82vw,420px);scroll-snap-align:start;transition:transform .35s cubic-bezier(.2,.7,.2,1),opacity .35s}}
.tile:before{{content:"";position:absolute;inset:8% 6% 18%;border-radius:30px;background:rgb(var(--glow));filter:blur(38px);opacity:0;transition:opacity .4s;z-index:-1}}
.art{{position:relative;aspect-ratio:16/9;border-radius:14px;overflow:hidden;background:#111;box-shadow:0 0 0 1px var(--line)}}
.art img{{width:100%;height:100%;object-fit:cover}}
.playb{{position:absolute;left:50%;top:50%;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);opacity:0;transform:scale(.85);transition:opacity .3s,transform .3s}}
.playb svg{{width:24px;height:24px;fill:#fff;margin-left:3px}}
.cap{{display:flex;align-items:center;gap:10px;padding:12px 2px 0;font-size:13px;color:var(--sub)}}
.pill{{font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:5px 10px;border-radius:999px;background:rgba(var(--pc,62,107,255),.18);color:#f0f2f8;border:1px solid rgba(var(--pc,62,107,255),.45)}}
.pill.science{{background:rgba(62,107,255,.18);color:#a9bdff;border:1px solid rgba(62,107,255,.4)}}
.pill.history{{background:rgba(255,255,255,.08);color:#e3e6ee;border:1px solid rgba(255,255,255,.2)}}
.go{{margin-left:auto;color:var(--ink);font-weight:600}}.go:after{{content:" \\203A"}}
@media(hover:hover){{.track:hover .tile{{opacity:.6}}.track .tile:hover{{opacity:1;transform:translateY(-6px) scale(1.03)}}.tile:hover:before{{opacity:.45}}.tile:hover .playb{{opacity:1;transform:scale(1)}}}}

/* series banners */
.series{{padding:80px 0 10px}}
.sgrid{{display:grid;gap:18px}}@media(min-width:820px){{.sgrid{{grid-template-columns:1fr 1fr}}}}@media(min-width:1040px){{.sgrid.three{{grid-template-columns:1fr 1fr 1fr}}.sgrid.three .banner{{padding:30px 24px}}.sgrid.three .count{{left:24px}}}}
.banner{{position:relative;display:flex;flex-direction:column;justify-content:flex-end;min-height:320px;padding:34px 30px;border-radius:22px;overflow:hidden;border:1px solid var(--line);isolation:isolate}}
.banner:before{{content:"";position:absolute;inset:-10%;z-index:-1;transition:transform .8s cubic-bezier(.2,.7,.2,1)}}
.banner.sci:before{{background:radial-gradient(60% 70% at 78% 18%,rgba(62,107,255,.65),rgba(62,107,255,0) 70%),radial-gradient(40% 50% at 12% 90%,rgba(140,90,255,.35),rgba(140,90,255,0) 70%),linear-gradient(160deg,#0f1838,#070a16)}}
.banner.gen:before{{background:radial-gradient(60% 70% at 80% 15%,rgba(var(--sg),.55),rgba(var(--sg),0) 70%),radial-gradient(45% 55% at 10% 95%,rgba(62,107,255,.22),rgba(62,107,255,0) 70%),linear-gradient(160deg,#16131c,#07080d)}}
.banner.his:before{{background:radial-gradient(55% 75% at 50% -5%,rgba(255,255,255,.28),rgba(255,255,255,0) 70%),radial-gradient(50% 60% at 90% 100%,rgba(62,107,255,.22),rgba(62,107,255,0) 70%),linear-gradient(160deg,#1a1d26,#08090d)}}
.count{{position:absolute;top:24px;left:30px;font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:#d7ddf0;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);padding:6px 11px;border-radius:999px}}
.banner h3{{font-size:clamp(28px,3.4vw,40px);line-height:1.04;margin:0 0 8px;max-width:14ch}}
.banner p{{color:var(--sub);margin:0 0 20px;font-size:17px}}
.cta{{font-weight:600;font-size:15px}}.cta i{{display:inline-block;font-style:normal;transition:transform .3s}}
@media(hover:hover){{.banner:hover:before{{transform:scale(1.06)}}.banner:hover .cta i{{transform:translateX(6px)}}}}

/* proof */
.proof{{padding:80px 0 10px}}
.bento{{display:grid;gap:14px}}@media(min-width:760px){{.bento{{grid-template-columns:repeat(3,1fr)}}}}
.bc{{position:relative;padding:28px 26px;border-radius:20px;background:rgba(255,255,255,.035);border:1px solid var(--line);overflow:hidden}}
.bc:after{{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;background:radial-gradient(240px circle at var(--mx,-300px) var(--my,-300px),rgba(62,107,255,.9),transparent 60%);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;pointer-events:none}}
.bc b{{display:block;font-family:var(--disp);font-size:clamp(38px,5vw,54px);line-height:1;letter-spacing:-.04em;margin-bottom:10px}}
.bc b em{{font-style:normal;color:var(--blue)}}
.bc span{{color:var(--sub)}}

/* signup slot */
/*SIGNUP-CSS*/

/* social */
.social{{padding:80px 0 20px;text-align:center}}
.social h2{{font-size:clamp(30px,4.4vw,48px);margin-bottom:8px}}.social > .wrap > p{{color:var(--sub);margin:0 0 28px}}
.sgrid2{{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;text-align:left}}@media(min-width:760px){{.sgrid2{{grid-template-columns:repeat(3,1fr)}}}}
.soc{{display:flex;align-items:center;gap:14px;padding:18px;border-radius:16px;background:rgba(255,255,255,.04);border:1px solid var(--line);transition:transform .25s,box-shadow .25s,border-color .25s}}
.soc svg{{width:26px;height:26px;fill:currentColor;flex:none}}
.soc b{{display:block;font-size:16px}}.soc small{{display:block;color:var(--dim);font-size:13px;overflow:hidden;text-overflow:ellipsis}}
.soc span{{min-width:0}}
@media(max-width:420px){{.soc small{{display:none}}}}
@media(hover:hover){{.soc:hover{{transform:translateY(-3px);border-color:rgba(var(--g),.5);box-shadow:0 12px 34px rgba(var(--g),.22)}}}}

/* contact + footer */
.contact{{padding:80px 0 30px;text-align:center}}.contact h2{{font-size:clamp(26px,3.4vw,36px);margin-bottom:8px}}.contact p{{color:var(--sub);margin:0 0 14px}}
.mail{{font-family:var(--disp);font-size:clamp(20px,3vw,28px);color:#c9d6ff;min-height:44px;display:inline-flex;align-items:center}}.mail:hover{{color:#fff}}
footer{{border-top:1px solid var(--line);margin-top:50px;padding:24px 0 max(36px,env(safe-area-inset-bottom));color:var(--dim);font-size:12px}}
footer .wrap{{display:flex;flex-wrap:wrap;align-items:center;gap:0 22px}}footer a{{min-height:44px;display:inline-flex;align-items:center;color:var(--sub)}}footer p{{flex-basis:100%;margin:0 0 4px}}

/* reveal */
.reveal{{opacity:0;transform:translateY(24px);transition:opacity .55s ease,transform .55s cubic-bezier(.2,.7,.2,1);transition-delay:var(--d,0ms)}}
.reveal.in{{opacity:1;transform:none}}
@media(prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}.reveal{{opacity:1;transform:none;transition:none}}.stage{{transform:none!important;filter:none!important}}}}
</style>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav" id="nav"><div class="wrap">
  <a class="logo" href="#top"><img src="/assets/img/avatar-160.webp" width="30" height="30" alt="">The Behind Network</a>
  <nav aria-label="Sections">{''.join(f'<a href="#{sid}">{esc(S[sid]["short"])}</a>' for sid in LIVE)}<a href="#about">About</a><a href="#follow">Follow</a></nav>
  <a class="nbtn" href="{CH}?sub_confirmation=1" rel="noopener">Subscribe</a>
</div><span class="prog" id="prog"></span></header>

<main id="main">
<div class="hero" id="top">
  <div class="stage" id="stage"><picture>
    <source media="(max-width:699px)" srcset="{T['poster_tall']}" type="image/webp">
    <source srcset="{T['poster_wide']}" type="image/webp">
    <img src="/assets/img/trailer-poster-720.jpg" width="1280" height="720" alt="" fetchpriority="high"></picture>
    <video id="tv" muted playsinline loop preload="none" aria-label="The Behind Network trailer, playing without sound" data-wide="{T['wide']}" data-tall="{T['tall']}"></video></div>
  <button class="tvc" id="tvc" type="button" aria-label="Pause trailer"><svg viewBox="0 0 24 24"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg></button>
  <div class="vig"></div>
  <div class="hcopy wrap">
    <span class="kick">New on YouTube</span>
    <h1>The real story behind the movie.</h1>
    <p>Five-minute animated explainers on the science and history behind film.</p>
    <div class="ctas">
      <a class="btn p" href="{CH}?sub_confirmation=1" rel="noopener"><svg viewBox="0 0 24 24"><path d="{D['icons']['youtube']}"/></svg>Subscribe on YouTube</a>
      <a class="btn g" href="{TURL}" rel="noopener"><svg viewBox="0 0 24 24"><path d="M3 9v6h4l5 4V5L7 9H3zm13.5 3A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z"/></svg>Watch with sound</a>
    </div>
  </div>
</div>

<section class="brand" aria-label="The Behind Network"><div class="wrap"><div class="lbox reveal">
  <video id="logoloop" muted playsinline loop preload="none" poster="/assets/img/logo-loop-poster.webp" width="1600" height="720" aria-label="The Behind Network logo: an usher opens the door in the word Behind" data-src="/assets/video/logo-loop.mp4"></video>
</div></div></section>

{chr(10).join(shelf(sid) for sid in LIVE)}

<section class="series" id="about" aria-labelledby="series-h"><div class="wrap">
  <h2 id="series-h" class="sr-only" style="position:absolute;left:-9999px">The series</h2>
  <div class="sgrid{' three' if len(LIVE) % 3 == 0 else ''}">{''.join(banner(sid) for sid in LIVE)}</div>
</div></section>

<section class="proof" aria-label="About the episodes"><div class="wrap"><div class="bento">
  <div class="bc reveal"><b>5<em> min</em></b><span>Short enough to watch right after the credits.</span></div>
  <div class="bc reveal" style="--d:80ms"><b>100<em>%</em></b><span>Original animation, made for every episode.</span></div>
  <div class="bc reveal" style="--d:160ms"><b>Cited</b><span>Sources listed under every video.</span></div>
</div></div></section>

<!--SIGNUP-->

<section class="social" id="follow" aria-labelledby="follow-h"><div class="wrap">
  <h2 id="follow-h" class="reveal">Follow The Behind Network.</h2><p class="reveal">New episodes and clips, everywhere you watch.</p>
  <div class="sgrid2">{''.join(social(x) for x in D['socials'])}</div>
</div></section>

<section class="contact" id="contact"><div class="wrap reveal">
  <h2>Ideas, press or sponsorships?</h2><p>We read everything.</p>
  <a class="mail" href="mailto:behindnetworktv@gmail.com">behindnetworktv@gmail.com</a>
</div></section>
</main>

<footer><div class="wrap">
  <p>The Behind Network is independent and not affiliated with any film studio{'. Film titles belong to their owners.' if 'origins' not in LIVE else ' or comics publisher, including Marvel. Film titles and characters belong to their owners.'}</p>
  <span>&copy; 2026 The Behind Network</span><a href="/privacy.html">Privacy Policy</a>
</div></footer>

<script>
(function(){{
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var nav = document.getElementById('nav'), prog = document.getElementById('prog'), stage = document.getElementById('stage');
  var hero = document.getElementById('top'), ticking = false;
  function onScroll(){{
    var y = scrollY, h = hero.offsetHeight;
    nav.classList.toggle('solid', y > 40);
    var max = document.documentElement.scrollHeight - innerHeight;
    prog.style.transform = 'scaleX(' + (max > 0 ? y / max : 0) + ')';
    if (!reduce && y < h) {{ var t = y / h; stage.style.transform = 'scale(' + (1 + .08 * t) + ')'; stage.style.filter = 'brightness(' + (1 - .45 * t) + ')'; }}
    ticking = false;
  }}
  addEventListener('scroll', function(){{ if (!ticking) {{ ticking = true; requestAnimationFrame(onScroll); }} }}, {{passive:true}});
  onScroll();

  // logo loop: loads when it comes near the screen, plays only while visible
  var lv = document.getElementById('logoloop');
  if (lv && !reduce && 'IntersectionObserver' in window) {{
    new IntersectionObserver(function(es){{ es.forEach(function(e){{
      if (e.isIntersecting) {{ if (!lv.src) lv.src = lv.dataset.src; lv.play().catch(function(){{}}); }} else if (lv.src) lv.pause();
    }}); }}, {{rootMargin:'200px 0px'}}).observe(lv);
  }}

  // trailer: silent loop, loads after the page; not on Save-Data or reduced motion
  var tv = document.getElementById('tv'), tvc = document.getElementById('tvc');
  var saveData = navigator.connection && navigator.connection.saveData;
  var icoP = '<svg viewBox="0 0 24 24"><path d="M7 5h3.5v14H7zM13.5 5H17v14h-3.5z"/></svg>', icoR = '<svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg>';
  function setBtn(){{ var p = tv.paused; tvc.innerHTML = p ? icoR : icoP; tvc.setAttribute('aria-label', p ? 'Play trailer' : 'Pause trailer'); }}
  function startTv(){{
    tv.src = matchMedia('(max-width:699px)').matches ? tv.dataset.tall : tv.dataset.wide;
    tv.addEventListener('playing', function(){{ tv.classList.add('on'); setBtn(); }});
    tv.addEventListener('pause', setBtn);
    tvc.classList.add('on');
    var pr = tv.play(); if (pr && pr.catch) pr.catch(function(){{ setBtn(); }});
  }}
  if (tv && !saveData) {{
    tvc.addEventListener('click', function(){{ if (!tv.src) {{ startTv(); return; }} if (tv.paused) tv.play(); else tv.pause(); }});
    if (reduce) {{ tvc.classList.add('on'); tvc.innerHTML = icoR; tvc.setAttribute('aria-label', 'Play trailer'); }}
    else if (document.readyState === 'complete') startTv(); else addEventListener('load', startTv);
    document.addEventListener('visibilitychange', function(){{ if (!tv.src || reduce) return; if (document.hidden) tv.pause(); else tv.play().catch(function(){{}}); }});
  }}

  // reveal on scroll
  var els = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduce) {{
    var io = new IntersectionObserver(function(es){{ es.forEach(function(e){{ if (e.isIntersecting) {{ e.target.classList.add('in'); io.unobserve(e.target); }} }}); }}, {{rootMargin:'0px 0px -20px 0px'}});
    document.querySelectorAll('.track, .sgrid2, .sgrid').forEach(function(g){{ [].forEach.call(g.children, function(c, i){{ c.style.setProperty('--d', (i * 80) + 'ms'); }}); }});
    els.forEach(function(el){{ io.observe(el); }});
  }} else {{ els.forEach(function(el){{ el.classList.add('in'); }}); }}

  // shelf arrows + edge fade
  document.querySelectorAll('.row').forEach(function(row){{
    var tr = row.querySelector('.track'), fd = row.querySelector('.fade'), b = row.querySelectorAll('.arr');
    function upd(){{ var end = tr.scrollLeft + tr.clientWidth >= tr.scrollWidth - 8; fd.classList.toggle('end', end); if (b.length) {{ b[0].disabled = tr.scrollLeft < 8; b[1].disabled = end; }} }}
    b.forEach(function(x){{ x.addEventListener('click', function(){{ var c = tr.querySelector('.tile'); tr.scrollBy({{left: (c.offsetWidth + 18) * +x.getAttribute('data-dir'), behavior: reduce ? 'auto' : 'smooth'}}); }}); }});
    tr.addEventListener('scroll', upd, {{passive:true}}); addEventListener('resize', upd); upd();
  }});

  // spotlight border on proof cards
  document.querySelectorAll('.bc').forEach(function(c){{
    c.addEventListener('pointermove', function(e){{ var r = c.getBoundingClientRect(); c.style.setProperty('--mx', (e.clientX - r.left) + 'px'); c.style.setProperty('--my', (e.clientY - r.top) + 'px'); }});
    c.addEventListener('pointerleave', function(){{ c.style.setProperty('--mx', '-300px'); }});
  }});
}})();
</script>
</body>
</html>
'''
# Email signup: only built when site.json has signup.endpoint (WIRE CRM, double opt-in).
SU = D.get('signup') or {}
if SU.get('endpoint'):
    css = """/* signup */
.signup{padding:80px 0 10px}
.sbox{position:relative;max-width:640px;margin:0 auto;padding:clamp(28px,5vw,48px);border-radius:28px;text-align:center;background:radial-gradient(120% 90% at 50% 0,rgba(62,107,255,.28),rgba(62,107,255,0) 60%),rgba(255,255,255,.035);border:1px solid rgba(62,107,255,.3);overflow:hidden}
.sbox h2{font-size:clamp(30px,4.4vw,46px);margin-bottom:8px}.sbox > p{color:var(--sub);margin:0 0 24px}
.sform{max-width:440px;margin:0 auto;text-align:left}
.sform .fields{display:grid;gap:10px;margin-bottom:16px}
.sform input[type=email],.sform input[type=text]{width:100%;height:52px;padding:0 16px;border-radius:14px;border:1px solid rgba(255,255,255,.16);background:rgba(7,9,15,.6);color:var(--ink);font:400 17px var(--sans)}
.sform input::placeholder{color:var(--dim)}
.sform input[type=email]:focus,.sform input[type=text]:focus{outline:none;border-color:var(--blue);box-shadow:0 0 0 4px rgba(62,107,255,.25)}
.sform .check{display:flex;gap:12px;align-items:flex-start;margin:0 0 6px;padding:6px 0;min-height:44px;font-size:15px;line-height:1.45;color:var(--sub);cursor:pointer}
.sform .check input{width:20px;height:20px;margin:1px 0 0;flex:none;accent-color:var(--blue)}
.sform button{width:100%;margin-top:10px;border:0;cursor:pointer;font-family:inherit}
.sform button[disabled]{opacity:.6;cursor:default}
.sform .msg{min-height:1.4em;margin:14px 0 0;text-align:center;font-size:15px;color:var(--ink)}
.sform .msg.err{color:#ff8a80}
.sform .fine{margin:6px 0 0;text-align:center;font-size:13px;color:var(--dim)}.sform .fine a{color:var(--sub);text-decoration:underline}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}"""
    html = """<section class="signup" id="signup" aria-labelledby="signup-h"><div class="wrap"><div class="sbox reveal">
  <h2 id="signup-h">Pick what's next.</h2>
  <p>One email a week. Vote on the next episode.</p>
  <form class="sform" id="bn-signup" novalidate>
    <div class="fields">
      <label class="sr" for="bn-email">Email</label>
      <input id="bn-email" type="email" name="email" required autocomplete="email" inputmode="email" placeholder="Email">
      <label class="sr" for="bn-name">First name (optional)</label>
      <input id="bn-name" type="text" name="first_name" autocomplete="given-name" maxlength="60" placeholder="First name (optional)">
    </div>
    <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <label class="check"><input type="checkbox" name="consent" required> <span>Yes, send me The Behind Network weekly email. I can unsubscribe at any time.</span></label>
    <label class="check"><input type="checkbox" name="age_ok" required> <span>I am 13 or older.</span></label>
    <button class="btn p" type="submit">Join</button>
    <p class="msg" id="bn-msg" role="status" aria-live="polite"></p>
    <p class="fine">We'll email you a link to confirm. <a href="/privacy.html">Privacy Policy</a></p>
  </form>
</div></div></section>"""
    js = """
  // Email signup: posts to the WIRE CRM Behind Network endpoint (double opt-in).
  var form = document.getElementById('bn-signup');
  if (form) {
    var ENDPOINT = '""" + SU['endpoint'] + """';
    var msg = document.getElementById('bn-msg'), btn = form.querySelector('button');
    var say = function(t, bad){ msg.textContent = t; msg.className = bad ? 'msg err' : 'msg'; };
    var clear = function(){ if (msg.className === 'msg err') say(''); };
    form.addEventListener('input', clear); form.addEventListener('change', clear);
    form.addEventListener('submit', function(e){
      e.preventDefault();
      var email = form.email.value.trim();
      if (!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(email)) { say('Please enter a valid email address.', true); form.email.focus(); return; }
      if (!form.consent.checked) { say('Please tick the box to say yes to the weekly email.', true); return; }
      if (!form.age_ok.checked) { say('Please confirm you are 13 or older.', true); return; }
      var body = { email: email, first_name: form.first_name.value.trim(), website: form.website.value, consent: true, age_ok: true, page: location.pathname };
      btn.disabled = true; btn.textContent = 'Joining...'; say('');
      fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
        .then(function(r){ return r.json().catch(function(){ return {}; }).then(function(j){ return { ok: r.ok, j: j }; }); })
        .then(function(x){
          if (x.ok) { say(x.j.message || 'Thanks. Check your email to confirm.'); form.reset(); }
          else { say(x.j.message || 'That did not work. Please try again.', true); }
        })
        .catch(function(){ say('Something went wrong. Please try again.', true); })
        .then(function(){ btn.disabled = false; btn.textContent = 'Join'; });
    });
  }
"""
    page = page.replace('/*SIGNUP-CSS*/', css).replace('<!--SIGNUP-->', html)
    i = page.rfind('})();')
    page = page[:i] + js + page[i:]

open(OUT, 'w').write(page)
print('wrote', OUT, len(page), 'bytes')
