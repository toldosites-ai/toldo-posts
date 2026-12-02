#!/usr/bin/env python3
"""Gera index.html: a página para revisar a fila (o que vai sair e o que já saiu)."""
import datetime as dt, html, json
from pathlib import Path

R = Path(__file__).resolve().parent.parent
pub = {p["pasta"]: p for p in (json.loads((R / "publicados.json").read_text()) if (R / "publicados.json").exists() else [])}
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
cards = []
for d in sorted(p for p in (R / "fila").iterdir() if (p / "post.json").exists()):
    post = json.loads((d / "post.json").read_text())
    data = dt.date.fromisoformat(d.name[:10])
    q = lambda a: f"fila/{d.name}/{a}"
    if post["tipo"] == "reel":
        midia = f'<video src="{q(post["arquivos"][0])}" poster="{q(post.get("capa",""))}" controls preload="none" playsinline></video>'
    else:
        midia = '<div class="strip">' + "".join(f'<img src="{q(a)}" loading="lazy" alt="">' for a in post["arquivos"]) + "</div>"
    feito = pub.get(d.name)
    st = f'<a class="ok" href="{html.escape(feito["link"])}">publicado</a>' if feito else '<span class="wait">na fila</span>'
    cards.append(f'''<article><header><b>{DIAS[data.weekday()]}, {data:%d/%m}</b><span class="t">{post["tipo"]}</span>{st}</header>
{midia}<details><summary>Legenda</summary><pre>{html.escape(post["legenda"])}</pre></details>
<small>{d.name}</small></article>''')

(R / "index.html").write_text(f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Fila de posts · Toldo</title><style>
:root{{--ink:#1b2a24;--tom:#ef5a3c;--cream:#fbf3e4;--green:#1f5c45}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--cream);color:var(--ink);font:16px/1.45 system-ui,sans-serif}}
main{{max-width:760px;margin:0 auto;padding:24px 16px 60px}}h1{{font-size:28px;margin:0 0 4px}}p.s{{opacity:.7;margin:0 0 24px}}
article{{overflow:hidden;min-width:0;background:#fff;border-radius:18px;padding:16px;margin-bottom:18px;box-shadow:0 4px 18px rgba(0,0,0,.06)}}
header{{display:flex;gap:10px;align-items:center;margin-bottom:12px}}.t{{font-size:13px;background:#f1e4cc;border-radius:99px;padding:2px 10px}}
.ok,.wait{{margin-left:auto;font-size:13px;border-radius:99px;padding:2px 10px}}.ok{{background:var(--green);color:#fff;text-decoration:none}}.wait{{background:#eee}}
.strip{{width:100%;display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory}}.strip img{{height:300px;border-radius:10px;scroll-snap-align:start}}
video{{height:420px;max-width:100%;border-radius:12px;background:#000}}pre{{white-space:pre-wrap;font:inherit;background:#faf7f0;padding:12px;border-radius:10px}}
summary{{cursor:pointer;margin-top:10px;font-weight:600}}small{{opacity:.45}}
</style></head><body><main><h1>Fila de posts do @toldosites</h1>
<p class="s">Feed todo dia às 12h e story às 18h (horário de Brasília). Para tirar ou mudar um post, peça ao Claude.</p>
{"".join(cards)}</main></body></html>
''')
print("index.html ok")
