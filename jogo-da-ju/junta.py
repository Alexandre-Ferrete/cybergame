"""Junta o jogo num só ficheiro, jogo-da-ju.html, para enviar por mensagem."""
from pathlib import Path

pasta = Path(__file__).parent
ler = lambda nome: (pasta / nome).read_text("utf-8")
pagina = ler("index.html").replace('<link rel="stylesheet" href="estilo.css">', f"<style>\n{ler('estilo.css')}</style>")
for nome in ("conteudo.js", "jogo.js"):
    pagina = pagina.replace(f'<script src="{nome}"></script>', f"<script>\n{ler(nome)}</script>")
(pasta / "jogo-da-ju.html").write_text(pagina, "utf-8")
print("Feito: jogo-da-ju.html")
