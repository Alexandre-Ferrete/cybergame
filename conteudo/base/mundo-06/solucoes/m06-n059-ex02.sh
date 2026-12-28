python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'trabalhador.py'
t = p.read_text().replace('    apaga(mensagem)\n    try:\n        trata(mensagem)\n', '    try:\n        trata(mensagem)\n        apaga(mensagem)\n')
p.write_text(t)
FIM
trabalha
