#!/usr/bin/env python3
"""Build one Stateside edition from an edition JSON file.

usage: make_edition.py edition.json OUT_DIR
Needs CARTESIA_API_KEY in the environment, ffmpeg, Pillow.
Writes OUT_DIR/stateside.mp4, OUT_DIR/transcript.txt and OUT_DIR/cards/*.png.
"""
import base64, json, math, os, re, subprocess, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, 'fonts', 'bej-fraunces-500.woff2')
PM = os.path.join(HERE, 'fonts', 'ibm-plex-mono-500.ttf')
INK, GOLD, CREAM, MUTED = (13, 14, 11), (201, 162, 74), (237, 230, 214), (185, 179, 165)
VOICE = 'af346552-54bf-4c2b-a4d4-9d2820f51b6c'  # Valerie, the shows' voice
H = {'X-API-Key': os.environ.get('CARTESIA_API_KEY', ''), 'Cartesia-Version': '2026-03-01',
     'Content-Type': 'application/json'}


def f(p, s):
    return ImageFont.truetype(p, s)


def wrap(dr, t, ft, w):
    out, cur = [], ''
    for x in t.split():
        c = (cur + ' ' + x).strip()
        if dr.textlength(c, font=ft) <= w:
            cur = c
        else:
            out.append(cur)
            cur = x
    return out + ([cur] if cur else [])


def check_text(ed):
    errs = []
    for s in ed['segments']:
        for p in s['parts']:
            if re.search(r'\d', p):
                errs.append('digit in spoken text (write numbers in words): ' + p[:60])
            if re.search(r'\b[A-Z]{2,}\b', p) and not re.search(r'\b(?:[A-Z]\.){2,}', p):
                for w in re.findall(r'\b[A-Z]{2,}\b', p):
                    if w not in ('TV',):
                        errs.append('acronym "%s" must be dotted (e.g. H.B.C.U.) so it is read as letters' % w)
            if re.search(r'\b(this|good) (morning|afternoon|evening)\b|\btonight\b|\btoday at\b', p, re.I):
                errs.append('time-of-day wording (editions air all day): ' + p[:60])
        for c in s.get('cards', []):
            for k in ('head', 'meta', 'city'):
                if ':' in c.get(k, ''):
                    errs.append('colon on a card (not allowed): ' + c[k])
    if len(ed['segments']) < 3:
        errs.append('needs an intro, at least one story and an outro')
    return errs


def card(c, kind, n, total, date_label, path):
    im = Image.new('RGB', (1280, 720), INK)
    dr = ImageDraw.Draw(im)
    if kind == 'title':
        dr.rectangle([80, 250, 200, 254], fill=GOLD)
        dr.text((80, 280), 'Stateside', font=f(FR, 132), fill=CREAM)
        dr.text((80, 450), c['meta'].upper(), font=f(PM, 26), fill=GOLD)
    else:
        dr.text((80, 64), 'STATESIDE', font=f(PM, 26), fill=GOLD)
        r = 'BLACK BUSINESS ACROSS AMERICA'
        dr.text((1200 - dr.textlength(r, font=f(PM, 22)), 68), r, font=f(PM, 22), fill=MUTED)
        dr.rectangle([80, 110, 1200, 112], fill=GOLD)
        dr.text((80, 160), c['city'].upper(), font=f(PM, 30), fill=GOLD)
        y = 220
        lines = wrap(dr, c['head'], f(FR, 64), 1120)
        if len(lines) > 3:
            raise SystemExit('headline too long for the card: ' + c['head'])
        for ln in lines:
            dr.text((80, y), ln, font=f(FR, 64), fill=CREAM)
            y += 78
        y += 18
        dr.rectangle([80, y, 140, y + 4], fill=GOLD)
        y += 30
        ml = wrap(dr, c['meta'], f(PM, 28), 1120)
        if len(ml) > 2:
            raise SystemExit('meta line too long for the card: ' + c['meta'])
        for ln in ml:
            dr.text((80, y), ln, font=f(PM, 28), fill=MUTED)
            y += 40
        dr.text((80, 640), c['src'], font=f(PM, 22), fill=MUTED)
        lab = 'STORY %d OF %d' % (n, total)
        dr.text((1200 - dr.textlength(lab, font=f(PM, 24)), 637), lab, font=f(PM, 24), fill=GOLD)
    im.save(path)


def voice(text, pcm_path):
    body = {'model_id': 'sonic-3.5', 'transcript': text, 'voice': {'mode': 'id', 'id': VOICE},
            'output_format': {'container': 'raw', 'encoding': 'pcm_s16le', 'sample_rate': 44100},
            'language': 'en', 'add_timestamps': True}
    req = urllib.request.Request('https://api.cartesia.ai/tts/sse', data=json.dumps(body).encode(), headers=H)
    pcm, starts = b'', []
    for line in urllib.request.urlopen(req, timeout=240):
        line = line.decode().strip()
        if line.startswith('data:'):
            ev = json.loads(line[5:])
            if ev.get('type') == 'chunk':
                pcm += base64.b64decode(ev['data'])
            if ev.get('type') == 'timestamps':
                starts += ev['word_timestamps']['start']
    open(pcm_path, 'wb').write(pcm)
    return len(pcm) / 2 / 44100, starts


def main(ed_path, out):
    ed = json.load(open(ed_path))
    errs = check_text(ed)
    if errs:
        raise SystemExit('EDITION REJECTED:\n- ' + '\n- '.join(errs))
    os.makedirs(os.path.join(out, 'cards'), exist_ok=True)
    stories = [s for s in ed['segments'] if s['kind'] == 'story']
    GAP, LEAD, XF = 0.7, 0.4, 0.45
    t, cards, audio, n = LEAD, [], [], 0
    for i, s in enumerate(ed['segments']):
        pcm = os.path.join(out, 'seg%02d.pcm' % i)
        dur, starts = voice(' '.join(s['parts']), pcm)
        idx, cuts = 0, []
        for p in s['parts']:
            cuts.append(starts[idx] if idx < len(starts) else 0)
            idx += len(p.split())
        if s['kind'] == 'story':
            n += 1
        cs = s['cards'] if s['kind'] == 'story' else [{'meta': s['meta']}] * len(s['parts'])
        for k, c in enumerate(cs):
            png = os.path.join(out, 'cards', '%02d_%d.png' % (i, k))
            card(c, s['kind'], n, len(stories), ed['date_label'], png)
            cards.append((png, t + (cuts[k] - 0.15 if k else -0.25)))
        audio.append((pcm, t))
        t += dur + GAP
    total = t + 0.3
    cards[0] = (cards[0][0], 0.0)
    seg = [(p, st, (cards[i + 1][1] if i + 1 < len(cards) else total) - st) for i, (p, st) in enumerate(cards)]
    inputs, fl = [], []
    for i, (png, st, d) in enumerate(seg):
        dd = d + (XF if i + 1 < len(seg) else 0)
        nf = int(dd * 30) + 1
        inputs += ['-loop', '1', '-framerate', '30', '-t', '%.3f' % dd, '-i', png]
        fl.append("[%d:v]scale=2560:1440,zoompan=z='1+0.035*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                  ":d=1:s=1280x720:fps=30,format=yuv420p,settb=AVTB[v%d]" % (i, nf, i))
    prev, off = 'v0', 0.0
    for i in range(1, len(seg)):
        off += seg[i - 1][2]
        fl.append('[%s][v%d]xfade=transition=fade:duration=%.2f:offset=%.3f[x%d]' % (prev, i, XF, off, i))
        prev = 'x%d' % i
    ai = len(seg)
    for j, (pcm, st) in enumerate(audio):
        inputs += ['-f', 's16le', '-ar', '44100', '-ac', '1', '-i', pcm]
        fl.append('[%d:a]adelay=%d|%d,apad[a%d]' % (ai + j, st * 1000, st * 1000, j))
    fl.append('%samix=inputs=%d:normalize=0,atrim=0:%.3f,aresample=48000,loudnorm=I=-16:TP=-1.5[aout]'
              % (''.join('[a%d]' % j for j in range(len(audio))), len(audio), total))
    mp4 = os.path.join(out, 'stateside.mp4')
    subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y'] + inputs +
                   ['-filter_complex', ';'.join(fl), '-map', '[%s]' % prev, '-map', '[aout]', '-t', '%.3f' % total,
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-r', '30', '-g', '60',
                    '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', mp4],
                   check=True)
    # Speech check: transcribe the finished audio back so a person can compare it with the script.
    wav = os.path.join(out, 'check.wav')
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', mp4, '-vn', '-ac', '1', '-ar', '16000', wav], check=True)
    r = subprocess.run(['curl', '-s', 'https://api.cartesia.ai/stt', '-H', 'X-API-Key: ' + H['X-API-Key'],
                        '-H', 'Cartesia-Version: 2026-03-01', '-F', 'model=ink-whisper', '-F', 'language=en',
                        '-F', 'file=@' + wav], capture_output=True, text=True)
    open(os.path.join(out, 'transcript.txt'), 'w').write(json.loads(r.stdout).get('text', ''))
    for x in os.listdir(out):
        if x.endswith('.pcm') or x == 'check.wav':
            os.remove(os.path.join(out, x))
    print('built', mp4, '%.1fs' % total)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
