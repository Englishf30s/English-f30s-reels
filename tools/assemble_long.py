#!/usr/bin/env python3
"""Assemble the Sunday long reel (20 phrases, mother Darija / girl English, lip-synced).
Usage: python3 assemble_long.py WORKDIR MUSIC_WAV OUT_MP4
WORKDIR must contain c1.mp4..c5.mp4 (Canva clips, 4 phrase pairs each) and L/ (layers from render_long.js).
Timing: per clip, speech is split into 8 segments by loudness (mother, girl, mother, girl...).
If 8 segments are not found, it falls back to faster-whisper English word timings (girl lines)."""
import subprocess, json, sys, os
import numpy as np
W, MUSIC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
END = 3.4

def pcm(path):
    raw = subprocess.run(['ffmpeg','-loglevel','error','-i',path,'-vn','-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def segments(a):
    hop = 160
    e = np.array([np.sqrt((a[i:i+400]**2).mean()) for i in range(0, len(a)-400, hop)])
    for gap in (0.18, 0.25, 0.3, 0.35, 0.4, 0.12, 0.1):
        segs = []; s = None
        for i, v in enumerate(e > 0.02):
            t = i*hop/16000
            if v and s is None: s = t
            if not v and s is not None:
                if t - s > 0.12: segs.append([s, t])
                s = None
        m = []
        for x in segs:
            if m and x[0] - m[-1][1] < gap: m[-1][1] = x[1]
            else: m.append(list(x))
        m = [x for x in m if x[1] - x[0] > 0.25]
        if len(m) == 8: return m
    return None

def whisper_fallback(a):
    from faster_whisper import WhisperModel
    mdl = WhisperModel('small', device='cpu', compute_type='int8')
    segs, _ = mdl.transcribe(a, language='en', beam_size=5, word_timestamps=True)
    words = [w for s in segs for w in s.words]
    # girl lines start at the first word after a gap > 0.45 s; mother lines are 4 evenly spaced shots
    raise SystemExit('Could not split speech into 8 segments; check the clip by hand: ' + ' '.join(f'{w.start:.2f}:{w.word}' for w in words))

timing = {}
for c in range(1, 6):
    a = pcm(f'{W}/c{c}.mp4')
    m = segments(a)
    if m is None: whisper_fallback(a)
    timing[c] = dict(M=[m[0][0], m[2][0], m[4][0], m[6][0]], G=[m[1][0], m[3][0], m[5][0], m[7][0]], E=m[7][1])
json.dump(timing, open(f'{W}/timing.json', 'w'), indent=1)
os.makedirs(f'{W}/seg', exist_ok=True); total = 0
for c in range(1, 6):
    T = timing[c]; L = T['E'] + 0.55; Lt = L + (END if c == 5 else 0)
    ins = ['-i', f'{W}/c{c}.mp4', '-i', f'{W}/L/badge.png']
    fl = [f"[0:v]scale=1098:1920,crop=1080:1920,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration={END+0.5 if c==5 else 0.5},trim=duration={Lt:.3f},setpts=PTS-STARTPTS[v0]", "[v0][1]overlay[v1]"]
    n = 1; idx = 2
    for k in range(4):
        i = (c-1)*4 + k + 1
        a0 = 0 if k == 0 else T['M'][k] - 0.15
        b0 = (T['M'][k+1] - 0.15) if k < 3 else L
        g0 = T['G'][k] - 0.1
        for name, st in ((f'head{i:02d}', a0), (f'card{i:02d}', a0), (f'en{i:02d}', g0)):
            ins += ['-i', f'{W}/L/{name}.png']
            fl.append(f"[v{n}][{idx}]overlay=enable='between(t,{st:.3f},{b0-0.001:.3f})'[v{n+1}]"); n += 1; idx += 1
    if c == 5:
        ins += ['-i', f'{W}/L/end.png']; fl.append(f"[v{n}][{idx}]overlay=enable='gte(t,{L:.3f})'[v{n+1}]"); n += 1
    subprocess.run(['ffmpeg','-loglevel','error','-y',*ins,'-filter_complex',';'.join(fl),'-map',f'[v{n}]','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',f'{W}/seg/v{c}.mp4'], check=True)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'{W}/c{c}.mp4','-vn','-af',f'atrim=duration={L:.3f},afade=t=out:st={L-0.12:.3f}:d=0.12,apad=pad_dur={END if c==5 else 0},atrim=duration={Lt:.3f},asetpts=PTS-STARTPTS','-ar','44100','-ac','2',f'{W}/seg/a{c}.wav'], check=True)
    total += Lt
open(f'{W}/seg/list.txt','w').write(''.join(f"file 'v{c}.mp4'\n" for c in range(1, 6)))
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',f'{W}/seg/list.txt','-c','copy',f'{W}/seg/video.mp4'], check=True)
mix = (f"[0][1][2][3][4]concat=n=5:v=0:a=1,apad=pad_dur=4,loudnorm=I=-15:TP=-1.5:LRA=9,atrim=duration={total:.3f},asetpts=PTS-STARTPTS[v];"
       f"[5]atrim=duration={total:.3f},volume=0.07,aformat=channel_layouts=stereo[m];"
       f"[v][m]amix=inputs=2:normalize=0:duration=first,afade=t=out:st={total-1.2:.2f}:d=1.2,alimiter=limit=0.95[o]")
subprocess.run(['ffmpeg','-loglevel','error','-y',*sum([['-i',f'{W}/seg/a{c}.wav'] for c in range(1,6)],[]),'-i',MUSIC,'-filter_complex',mix,'-map','[o]','-ar','44100',f'{W}/seg/audio.wav'], check=True)
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'{W}/seg/video.mp4','-i',f'{W}/seg/audio.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',OUT], check=True)
print(json.dumps(dict(total=round(total,2), timing=timing)))
