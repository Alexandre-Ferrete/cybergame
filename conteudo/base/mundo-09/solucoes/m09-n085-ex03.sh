python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'regista.py'
t = p.read_text()
i = t.index('with open')
p.write_text(t[:i] + '''caminho = casa / "registo.csv"
vistos = {linha[0] for linha in csv.reader(open(caminho)) if linha} if caminho.exists() else set()

with open(caminho, "a", newline="") as registo:
    for ficheiro in sorted(casa.glob("entrada/*.json")):
        try:
            encomenda = json.loads(ficheiro.read_text())
            linha = [encomenda["id"], encomenda["livro"]]
        except (json.JSONDecodeError, KeyError):
            ficheiro.rename(casa / "rejeitados" / ficheiro.name)
            continue
        if linha[0] not in vistos:
            csv.writer(registo).writerow(linha)
            vistos.add(linha[0])
''')
FIM
python3 ~/regista.py
