"""Prints the YouTube ids of every Behind episode WIRE Media has uploaded, for the "Release episodes" workflow.

Usage (any agent with WIRE Media and gh, e.g. the sweep):
  1. WIRE Media call_app_action GET /api/publishing/state  (the answer is large; save it to a file)
  2. python3 _build/wire_media_ids.py STATE_FILE > ids.json
  3. gh api -X POST repos/wiremiami/behindnetworktv-site/actions/workflows/release-episodes.yml/dispatches \
       -f ref=main -f "inputs[ids]=$(cat ids.json)"
The workflow saves the ids into _build/schedule.json and adds each episode to the site once it is public.
Only YouTube episodes (format Video) of brand behind with a YouTube id and a series playlist are listed.
"""
import json, sys

d = json.load(open(sys.argv[1]))
d = d.get('json', d)  # call_app_action wraps the app's answer in {"status", "ok", "json"}
out = []
for p in d.get('post', []):
    if p.get('channel') == 'YouTube' and p.get('format') == 'Video' and p.get('brand') == 'behind' \
            and p.get('remote_id') and p.get('yt_playlist') and p.get('yt_title'):
        r = p.get('receipt') or {}
        out.append({'title': p['yt_title'], 'youtube': p['remote_id'], 'series': p['yt_playlist'],
                    'public': r.get('publish_at') or p.get('instant') or ''})
out.sort(key=lambda x: x['public'])
print(json.dumps(out, separators=(',', ':')))
