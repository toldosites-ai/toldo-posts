#!/usr/bin/env python3
"""Publica no Instagram o próximo post da fila cuja data já chegou.

Fila: fila/AAAA-MM-DD-nome/post.json
  {"tipo": "carrossel" | "imagem" | "reel",
   "legenda": "...",          # story: sem legenda (a API não aceita)
   "arquivos": ["slide-1.png", ...]   # carrossel/imagem: imagens; reel: ["video.mp4"]
   "capa": "capa.png"}                 # só reel, opcional

As mídias precisam estar no ar por URL pública (GitHub Pages deste repositório).
Segredos (GitHub > Settings > Secrets > Actions):
  IG_TOKEN    token da API do Instagram (nunca vai para o código)
  IG_USER_ID  opcional; se faltar, o script descobre pelo token
Variável:
  MEDIA_BASE  ex.: https://usuario.github.io/toldo-posts
Uso: python scripts/publicar.py [--dry-run] [--pasta NOME] [--so feed|story]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FILA = RAIZ / "fila"
LOG = RAIZ / "publicados.json"
VERSAO = "v23.0"
FUSO = dt.timezone(dt.timedelta(hours=-3))  # horário de Brasília


def host(token):
    return f"https://graph.instagram.com/{VERSAO}" if token.startswith("IG") else f"https://graph.facebook.com/{VERSAO}"


def chamar(metodo, url, params, token):
    params = dict(params, access_token=token)
    dados = urllib.parse.urlencode(params).encode()
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + dados.decode())
    else:
        req = urllib.request.Request(url, data=dados, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors="replace").replace(token, "***")
        raise SystemExit(f"Erro da API ({e.code}) em {url.split('?')[0]}: {corpo}")


def descobrir_usuario(token):
    if os.environ.get("IG_USER_ID"):
        return os.environ["IG_USER_ID"]
    h = host(token)
    if token.startswith("IG"):
        return chamar("GET", f"{h}/me", {"fields": "user_id,username"}, token)["user_id"]
    contas = chamar("GET", f"{h}/me/accounts", {"fields": "instagram_business_account"}, token)
    for c in contas.get("data", []):
        if c.get("instagram_business_account"):
            return c["instagram_business_account"]["id"]
    raise SystemExit("Não achei a conta do Instagram ligada a esse token. Defina o segredo IG_USER_ID.")


def esperar_pronto(cid, token, limite=600):
    h, inicio = host(token), time.time()
    while time.time() - inicio < limite:
        st = chamar("GET", f"{h}/{cid}", {"fields": "status_code,status"}, token)
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise SystemExit(f"Mídia recusada pelo Instagram: {st}")
        time.sleep(8)
    raise SystemExit("O Instagram demorou demais para processar a mídia.")


def publicados():
    return json.loads(LOG.read_text()) if LOG.exists() else []


def eh_story(pasta):
    return json.loads((pasta / "post.json").read_text())["tipo"] == "story"


def proximo(forcar=None, so=None):
    feitos = {p["pasta"] for p in publicados()}
    hoje = dt.datetime.now(FUSO).date().isoformat()
    for pasta in sorted(p for p in FILA.iterdir() if (p / "post.json").exists()):
        if forcar and pasta.name != forcar:
            continue
        if pasta.name in feitos:
            continue
        if not forcar and pasta.name[:10] > hoje:
            continue
        if so and not forcar and (so == "story") != eh_story(pasta):
            continue
        return pasta
    return None


def publicar(pasta, token, uid, base):
    post = json.loads((pasta / "post.json").read_text())
    h = host(token)
    url = lambda arq: f"{base}/fila/{urllib.parse.quote(pasta.name)}/{urllib.parse.quote(arq)}"
    for arq in post["arquivos"] + ([post["capa"]] if post.get("capa") else []):
        if not (pasta / arq).exists():
            raise SystemExit(f"Arquivo faltando: {pasta.name}/{arq}")
    tipo = post["tipo"]
    if tipo == "imagem":
        cid = chamar("POST", f"{h}/{uid}/media", {"image_url": url(post["arquivos"][0]), "caption": post["legenda"]}, token)["id"]
    elif tipo == "story":
        arq = post["arquivos"][0]
        chave = "video_url" if arq.endswith(".mp4") else "image_url"
        cid = chamar("POST", f"{h}/{uid}/media", {"media_type": "STORIES", chave: url(arq)}, token)["id"]
    elif tipo == "reel":
        p = {"media_type": "REELS", "video_url": url(post["arquivos"][0]), "caption": post["legenda"], "share_to_feed": "true"}
        if post.get("capa"):
            p["cover_url"] = url(post["capa"])
        cid = chamar("POST", f"{h}/{uid}/media", p, token)["id"]
    elif tipo == "carrossel":
        filhos = []
        for arq in post["arquivos"][:10]:
            f = chamar("POST", f"{h}/{uid}/media", {"image_url": url(arq), "is_carousel_item": "true"}, token)["id"]
            esperar_pronto(f, token)
            filhos.append(f)
        cid = chamar("POST", f"{h}/{uid}/media", {"media_type": "CAROUSEL", "children": ",".join(filhos), "caption": post["legenda"]}, token)["id"]
    else:
        raise SystemExit(f"Tipo desconhecido: {tipo}")
    esperar_pronto(cid, token)
    mid = chamar("POST", f"{h}/{uid}/media_publish", {"creation_id": cid}, token)["id"]
    link = chamar("GET", f"{h}/{mid}", {"fields": "permalink"}, token).get("permalink", "")
    log = publicados()
    log.append({"pasta": pasta.name, "id": mid, "link": link, "quando": dt.datetime.now(FUSO).isoformat(timespec="minutes")})
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n")
    print(f"Publicado: {pasta.name} -> {link}")


def main():
    args = sys.argv[1:]
    forcar = args[args.index("--pasta") + 1] if "--pasta" in args else None
    if "--verificar" in args:
        token = os.environ.get("IG_TOKEN", "").strip()
        if not token:
            raise SystemExit("Falta o segredo IG_TOKEN.")
        uid = descobrir_usuario(token)
        h = host(token)
        perfil = chamar("GET", f"{h}/{uid}", {"fields": "username,media_count"}, token)
        print(f"Token OK: @{perfil.get('username')} com {perfil.get('media_count')} publicações.")
        midias = chamar("GET", f"{h}/{uid}/media", {"fields": "timestamp,media_type,caption", "limit": "50"}, token)
        for m in midias.get("data", []):
            print(m.get("timestamp", "")[:10], m.get("media_type"), (m.get("caption") or "").split("\n")[0][:70])
        return
    so = args[args.index("--so") + 1] if "--so" in args else None
    pasta = proximo(forcar, so)
    if not pasta:
        print("Nada para publicar hoje.")
        return
    if "--dry-run" in args:
        print(f"Publicaria: {pasta.name}")
        return
    token = os.environ.get("IG_TOKEN", "").strip()
    base = os.environ.get("MEDIA_BASE", "").rstrip("/")
    if not token or not base:
        raise SystemExit("Faltam IG_TOKEN e/ou MEDIA_BASE.")
    publicar(pasta, token, descobrir_usuario(token), base)


if __name__ == "__main__":
    main()
