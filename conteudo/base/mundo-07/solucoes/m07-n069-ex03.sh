python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'resposta.py'
t = p.read_text()
t = t.replace('bloqueados = []', 'nunca = (AQUI / "nunca.txt").read_text().split()\nbloqueados = []')
t = t.replace('    bloqueados.append(alerta["ip"])', '    ip = alerta["ip"]\n    if alerta["gravidade"] == "alta" and ip not in nunca and ip not in bloqueados:\n        bloqueados.append(ip)')
p.write_text(t)
FIM
python3 ~/resposta.py; cat ~/bloqueados.txt
