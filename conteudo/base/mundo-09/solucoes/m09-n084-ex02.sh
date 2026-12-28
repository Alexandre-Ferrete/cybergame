python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'recebe.py'
t = p.read_text()
i = t.index('for ficheiro')
p.write_text(t[:i] + '''for ficheiro in casa.glob("entrada/*.csv"):
    soma = ficheiro.with_name(ficheiro.name + ".sha256")
    if not soma.exists():
        continue
    if hashlib.sha256(ficheiro.read_bytes()).hexdigest() == soma.read_text().strip():
        ficheiro.rename(casa / "prontos" / ficheiro.name)
        soma.unlink()
    else:
        ficheiro.rename(casa / "rejeitados" / ficheiro.name)
        soma.rename(casa / "rejeitados" / soma.name)
''')
FIM
python3 ~/recebe.py
