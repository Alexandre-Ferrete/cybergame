python3 - <<'FIM' > ~/inventario.csv
import hashlib
from pathlib import Path
for p in sorted(Path('/srv/producao').glob('*.tar.gz')):
    nome = p.name.removesuffix('.tar.gz')
    soma = hashlib.sha256(p.read_bytes()).hexdigest()
    achada = 'desconhecida'
    for s in Path('/srv/armazem', nome).glob('*/*.sha256'):
        if s.read_text().strip() == soma:
            achada = s.parent.name
    print(f'{nome},{achada}')
FIM
