python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'limpa.py'
t = p.read_text()
t = t.replace('for copia in pasta.glob("*.tar"):', 'copias = sorted(pasta.glob("*.tar"), key=lambda f: f.stat().st_mtime, reverse=True)\nfor copia in copias[3:]:')
t = t.replace('        copia.unlink()\n', '        if "--ensaio" not in sys.argv:\n            copia.unlink()\n')
p.write_text(t)
FIM
python3 ~/limpa.py ~/copias 7 --ensaio
