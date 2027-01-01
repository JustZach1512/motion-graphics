"""One self-contained HTML page to hear every take, compare and choose. Works offline, on a phone, anywhere."""
import base64
import html
import io
import json
import os
import subprocess
import tempfile

import numpy as np

from .finish import export, ffmpeg

T = {
    'en': dict(pick='Choose', picked='Chosen', none='Tap “Choose” on the takes you like, then paste the list in the chat.', copy='Copy my choices', copied='Copied', play='Play', best='I would start with this one',
               note='Use headphones if you can. Claude measures sound but cannot hear it, so your ears decide.', loop='loops'),
    'es': dict(pick='Elegir', picked='Elegida', none='Toca «Elegir» en las tomas que te gusten y pega la lista en el chat.', copy='Copiar mi selección', copied='Copiado', play='Oír', best='Yo empezaría por esta',
               note='Mejor con auriculares. Claude mide el sonido pero no puede oírlo, así que deciden tus oídos.', loop='en bucle'),
}


def _audio(x, kbps=192):
    """Audio -> data URI (mp3 when ffmpeg is there, wav otherwise)."""
    with tempfile.TemporaryDirectory() as d:
        w = export(os.path.join(d, 'a'), x, ('wav',))[0]
        if ffmpeg():
            o = os.path.join(d, 'a.mp3')
            if subprocess.run([ffmpeg(), '-y', '-v', 'error', '-i', w, '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', o]).returncode == 0:
                return 'data:audio/mpeg;base64,' + base64.b64encode(open(o, 'rb').read()).decode()
        return 'data:audio/wav;base64,' + base64.b64encode(open(w, 'rb').read()).decode()


def _sonogram(x, w=520, h=96):
    """The sound drawn as ink on paper (time across, pitch upwards), as a transparent PNG data URI."""
    try:
        from matplotlib import image
        from .measure import _logspec
    except ImportError:
        return ''
    S = _logspec(x[:48000 * 40], w)
    mx = np.percentile(S, 99.8)
    A = np.clip((S - mx + 62) / 62, 0, 1) ** 1.5
    r = np.linspace(0, A.shape[0] - 1, h).astype(int)
    c = np.linspace(0, A.shape[1] - 1, w).astype(int)
    A = np.round(A[r][:, c][::-1] * 24) / 24
    img = np.zeros((h, w, 4))
    img[..., 3] = A
    b = io.BytesIO()
    image.imsave(b, img, format='png')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def _take(k, t, cls='take', size=(520, 96), kbps=192):
    e = html.escape
    warn = ''.join(f'<li>{e(q)}</li>' for q in k.get('warn', []))
    return f'''<li class="{cls}" data-id="{e(k['id'])}"><button class="play" aria-label="{t['play']}: {e(k['id'])}"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="i1" d="M8 5v14l11-7z"/><path class="i2" d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg></button>
<div class="mid"><div class="pic" role="slider" tabindex="0" aria-label="{e(k['id'])}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><img src="{_sonogram(k['audio'], *size)}" alt=""><i></i></div>
<div class="row"><span class="id">{e(k.get('label') or k['id'])}</span><span class="info">{e(k.get('info', ''))}{' · ' + t['loop'] if k.get('loop') else ''}</span></div>{f'<ul class="warn">{warn}</ul>' if warn else ''}</div>
<button class="pick" aria-pressed="false">{t['pick']}</button><audio preload="none" {'loop' if k.get('loop') else ''} src="{_audio(k['audio'], kbps)}"></audio></li>'''


def write(path, groups, title='Sounds', lang='en', kbps=192, best=None, extra=''):
    """groups: [{'name', 'about', 'takes': [{'id', 'audio', 'info', 'label', 'warn': [...], 'loop': bool}]}]
    best: id of the take to show large at the top. extra: HTML added after the groups."""
    t = T.get(lang, T['en'])
    every = [k for g in groups for k in g['takes']]
    top = next((k for k in every if k['id'] == best), every[0])
    hero = f'<ul class="hero" aria-label="{t["best"]}">{_take(top, t, "take big", (1200, 260), kbps)}</ul>'
    cards = ''.join(f'<section><h2>{html.escape(g["name"])}</h2>' + (f'<p class="about">{html.escape(g["about"])}</p>' if g.get('about') else '')
                    + '<ul class="takes">' + ''.join(_take(k, t, kbps=kbps) for k in g['takes']) + '</ul></section>' for g in groups)
    page = (_HTML.replace('%LANG%', lang if lang in T else 'en').replace('%TITLE%', html.escape(title)).replace('%NOTE%', t['note']).replace('%BEST%', t['best']).replace('%NONE%', t['none'])
            .replace('%COPY%', t['copy']).replace('%HERO%', hero).replace('%CARDS%', cards).replace('%EXTRA%', extra).replace('%T%', json.dumps(t, ensure_ascii=False)))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(page)
    return path


_HTML = '''<!DOCTYPE html>
<html lang="%LANG%"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%TITLE%</title>
<meta name="claude:search" content="A listening page for generated sound effects and music. Each take has a play button, a sonogram you can tap to jump, and a button to choose it; the chosen names can be copied. Black ink sonograms on a plain ground with a red playhead. Also: sound picker, audio comparison, sound board.">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#0e1211);--ink:light-dark(#0f1413,#eef2f0);--dim:light-dark(#55605d,#9aa6a2);--line:light-dark(#d9dfdd,#2a3230);--band:light-dark(#e9efed,#171d1b);--hot:light-dark(#d4281a,#ff6a55);--on:light-dark(#fff,#1b0603)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 "Avenir Next",Avenir,"Segoe UI",system-ui,sans-serif;overflow-x:clip;padding-bottom:120px}
header,main{max-width:1080px;margin:0 auto;padding:0 20px}header{padding-top:36px}h1{font-size:clamp(32px,6vw,52px);line-height:1.05;letter-spacing:-.02em;margin:0 0 10px;text-wrap:balance;font-weight:600}.note{color:var(--dim);margin:0 0 24px;max-width:58ch}
.band{background:var(--band);padding:20px 0 16px;margin-bottom:44px}.band>*{max-width:1080px;margin:0 auto;padding:0 20px}.band p{font-size:15px;font-weight:600;margin-bottom:8px}
ul{list-style:none;margin:0;padding:0}section{margin:0 0 44px}h2{font-size:24px;line-height:1.2;margin:0 0 4px;letter-spacing:-.01em;font-weight:600}.about{color:var(--dim);margin:0 0 14px;max-width:65ch}
.takes{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,470px),1fr));gap:0 40px}.takes .take{border-top:1px solid var(--line)}
.take{display:grid;grid-template-columns:48px minmax(0,1fr) auto;gap:14px;align-items:center;padding:14px 0}
button{font:inherit;cursor:pointer;color:inherit}.play{width:48px;height:48px;border-radius:50%;border:0;background:var(--ink);color:var(--bg);display:grid;place-items:center}.play svg{width:22px;height:22px;fill:currentColor}
.i2{display:none}.on .i1{display:none}.on .i2{display:inline}.on .play{background:var(--hot);color:var(--on)}
.pic{position:relative;height:56px;cursor:pointer;touch-action:manipulation;overflow:hidden}.pic img{position:absolute;inset:0;width:100%;height:100%;object-fit:fill}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .pic img{filter:invert(1)}}:root[data-theme=dark] .pic img{filter:invert(1)}
.pic i{position:absolute;top:0;bottom:0;left:0;width:2px;background:var(--hot);opacity:0}.on .pic i{opacity:1}
.row{display:flex;gap:4px 12px;justify-content:space-between;align-items:baseline;flex-wrap:wrap;margin-top:4px;font-size:15px}.id{font-weight:600;overflow-wrap:anywhere}.info{color:var(--dim);font-size:14px;font-variant-numeric:tabular-nums}
.pick{min-width:92px;min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--line);background:transparent;font-size:15px}.pick[aria-pressed=true]{background:var(--hot);border-color:var(--hot);color:var(--on);font-weight:600}
.big{grid-template-columns:72px minmax(0,1fr) auto;gap:20px;padding:0}.big .play{width:72px;height:72px}.big .play svg{width:32px;height:32px}.big .pic{height:clamp(130px,30vh,270px)}
.warn{color:var(--dim);font-size:14px;padding-left:18px;list-style:disc}
.bar{position:fixed;inset:auto 0 0;background:var(--bg);border-top:1px solid var(--line);padding:12px 20px calc(12px + env(safe-area-inset-bottom))}.bar div{max-width:1040px;margin:0 auto;display:flex;gap:14px;align-items:center;justify-content:space-between}
#list{font-size:15px;color:var(--dim);overflow-wrap:anywhere;max-height:3em;overflow:auto}#copy{flex:none;min-height:46px;padding:0 20px;border-radius:999px;border:0;background:var(--ink);color:var(--bg);font-weight:600}#copy[disabled]{opacity:.45;cursor:default}
:focus-visible{outline:3px solid var(--hot);outline-offset:2px}
@media (max-width:560px){.take{grid-template-columns:48px minmax(0,1fr);row-gap:8px}.pick{grid-column:2;justify-self:start}.big{grid-template-columns:minmax(0,1fr) auto}.big .mid{grid-column:1/-1;grid-row:1}.big .play{grid-row:2}.big .pick{grid-column:2;grid-row:2}}
</style></head><body><header><h1>%TITLE%</h1><p class="note">%NOTE%</p></header><div class="band"><p style="margin-top:0">%BEST%</p>%HERO%</div><main>%CARDS%%EXTRA%</main>
<div class="bar"><div><span id="list" aria-live="polite">%NONE%</span><button id="copy" disabled>%COPY%</button></div></div>
<script>
{const T=%T%,$=(s,e=document)=>[...e.querySelectorAll(s)];let cur=null;
const bar=(k,p)=>{k.querySelector('.pic i').style.left=p+'%';k.querySelector('.pic').setAttribute('aria-valuenow',Math.round(p))};
const stop=k=>{const a=k.querySelector('audio');a.pause();a.currentTime=0;k.classList.remove('on');bar(k,0);if(cur===k)cur=null};
const start=(k,at)=>{if(cur&&cur!==k)stop(cur);const a=k.querySelector('audio');cur=k;k.classList.add('on');const go=()=>{if(at!=null&&a.duration)a.currentTime=at*a.duration};if(a.readyState)go();else a.addEventListener('loadedmetadata',go,{once:true});a.play().catch(()=>stop(k))};
const tick=()=>{if(cur){const a=cur.querySelector('audio');if(a.duration)bar(cur,a.currentTime/a.duration*100)}requestAnimationFrame(tick)};tick();
const ids=()=>[...new Set($('.pick[aria-pressed=true]').map(b=>b.closest('.take').dataset.id))],list=document.getElementById('list'),copy=document.getElementById('copy');
const show=()=>{const i=ids();list.textContent=i.length?i.join(', '):T.none;copy.disabled=!i.length;copy.textContent=T.copy};
$('.take').forEach(k=>{const a=k.querySelector('audio'),w=k.querySelector('.pic'),p=k.querySelector('.pick');k.querySelector('.play').onclick=()=>k.classList.contains('on')?stop(k):start(k);a.onended=()=>stop(k);
if(w.getAttribute('role')){w.onclick=e=>{const r=w.getBoundingClientRect();start(k,(e.clientX-r.left)/r.width)};w.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();start(k)}if(a.duration&&/^Arrow(Left|Right)$/.test(e.key)){e.preventDefault();a.currentTime=Math.max(0,Math.min(a.duration-.01,a.currentTime+(e.key==='ArrowRight'?.5:-.5)))}}}
if(p)p.onclick=()=>{const on=p.getAttribute('aria-pressed')!=='true';$('.take').filter(q=>q.dataset.id===k.dataset.id).forEach(q=>{const b=q.querySelector('.pick');b.setAttribute('aria-pressed',on);b.textContent=on?T.picked:T.pick});show()}});
copy.onclick=async()=>{try{await navigator.clipboard.writeText(ids().join(', '))}catch(e){const r=document.createRange();r.selectNodeContents(list);const g=getSelection();g.removeAllRanges();g.addRange(r);try{document.execCommand('copy')}catch(e){}}copy.textContent=T.copied}}
</script></body></html>'''
