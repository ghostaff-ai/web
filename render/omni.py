"""Generate a short clip with Gemini Omni 1.2 Flash between a first and a last frame.

    GEMINI_API_KEY=... uv run -q --with requests python3 render/omni.py FIRST.jpg LAST.jpg OUT.mp4 SECONDS "PROMPT"

SECONDS is 3 to 10 (the model's range for two frames). The key comes from $GEMINI_API_KEY, else from
~/.config/ghostaff/gemini-ordago-credit.key (the Órdago billing account's prepaid AI Studio credit).
"""
import base64, json, os, sys, time

import requests

MODEL = 'gemini-omni-1.2-flash'
URL = 'https://generativelanguage.googleapis.com/v1beta/interactions'


def b64(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode()


def find_video(node):
    """The first {"type": "video", ...} anywhere in the response."""
    if isinstance(node, dict):
        if node.get('type') == 'video' and (node.get('data') or node.get('uri')):
            return node
        for v in node.values():
            hit = find_video(v)
            if hit: return hit
    elif isinstance(node, list):
        for v in node:
            hit = find_video(v)
            if hit: return hit
    return None


def main():
    first, last, out, seconds, prompt = sys.argv[1:6]
    seconds = int(seconds)
    if not 3 <= seconds <= 10: sys.exit('SECONDS must be 3 to 10')
    key = os.environ.get('GEMINI_API_KEY') or open(os.path.expanduser('~/.config/ghostaff/gemini-ordago-credit.key')).read().strip()
    head = {'x-goog-api-key': key, 'content-type': 'application/json'}
    body = {
        'model': MODEL,
        'input': [
            {'type': 'image', 'data': b64(first), 'mime_type': 'image/jpeg'},
            {'type': 'image', 'data': b64(last), 'mime_type': 'image/jpeg'},
            {'type': 'text', 'text': prompt},
        ],
        'response_format': {'type': 'video', 'duration': f'{seconds}s', 'resolution': '720p', 'aspect_ratio': os.environ.get('ASPECT', '16:9')},
    }
    t = time.time()
    print(f'asking {MODEL} for {seconds}s at 720p…', flush=True)
    r = requests.post(URL, headers=head, json=body, timeout=900)
    if r.status_code != 200:
        sys.exit(f'HTTP {r.status_code}: {r.text[:2000]}')
    res = r.json()
    video = find_video(res)
    if not video:
        sys.exit('no video in the answer: ' + json.dumps(res)[:2000])
    if video.get('data'):
        data = base64.b64decode(video['data'])
    else:
        name = video['uri'].split('/files/')[-1].split(':')[0]
        data = requests.get(f'https://generativelanguage.googleapis.com/v1beta/files/{name}:download',
                            params={'alt': 'media'}, headers={'x-goog-api-key': key}, timeout=300).content
    with open(out, 'wb') as f:
        f.write(data)
    usage = res.get('usage') or res.get('usage_metadata') or {}
    print(f'saved {out} ({len(data) // 1024} KB) in {time.time() - t:.0f}s; usage: {json.dumps(usage)}')


main()
