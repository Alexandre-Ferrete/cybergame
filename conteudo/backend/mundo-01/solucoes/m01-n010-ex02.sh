python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    with urllib.request.urlopen(PAGAMENTOS) as resposta:
        recibo = resposta.read().decode()
''', '''    try:
        with urllib.request.urlopen(PAGAMENTOS, timeout=2) as resposta:
            recibo = resposta.read().decode()
    except OSError:
        return jsonify({"erro": "os pagamentos não respondem"}), 503
''')
open(f, "w").write(t)
FIM
