# Posts automáticos do @toldosites

- `fila/` : cada pasta é um post (`AAAA-MM-DD-nome/post.json` + imagens ou vídeo). A data no nome é o dia em que ele sai.
- Todo dia às 12h (Brasília) o GitHub Actions roda `scripts/publicar.py` e publica o post do dia, se tiver.
- `publicados.json` : o que já saiu, com o link.
- `index.html` : página para revisar a fila (no ar pelo GitHub Pages).
- O token do Instagram fica só em Settings > Secrets > Actions > `IG_TOKEN`. Nunca no código.

Para tirar um post da fila: apague a pasta dele. Para mudar o dia: renomeie a data no nome da pasta.
Para publicar agora: Actions > "Publicar no Instagram" > Run workflow (pode escolher a pasta).
