cat > ~/verifica.py <<'FIM'
import json
import sys
import urllib.error
import urllib.request

falhas = 0
for site in json.load(open(sys.argv[1])):
    try:
        urllib.request.urlopen(site['url'], timeout=3)
    except OSError as erro:
        falhas += 1
        print('FALHOU', site['nome'], erro)
if falhas:
    sys.exit(1)
print('Tudo bem.')
FIM
python3 ~/verifica.py ~/sites.json
