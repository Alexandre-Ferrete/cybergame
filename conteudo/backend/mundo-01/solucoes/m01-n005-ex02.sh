python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('COMPRAS = []\n', 'COMPRAS = []\nPOR_CHAVE = {}\n')
t = t.replace('''    dados = request.get_json()
''', '''    chave = request.headers.get("Idempotency-Key")
    if chave in POR_CHAVE:
        return jsonify(POR_CHAVE[chave]), 201
    dados = request.get_json()
''').replace('''    COMPRAS.append(compra)
''', '''    COMPRAS.append(compra)
    if chave:
        POR_CHAVE[chave] = compra
''')
open(f, "w").write(t)
FIM
