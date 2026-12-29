python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    lugares = int(request.args.get("lugares"))
    return jsonify({"total": ESPETACULOS[id]["preco"] * lugares})
''', '''    try:
        lugares = int(request.args.get("lugares", ""))
    except ValueError:
        lugares = 0
    if lugares < 1:
        return jsonify({"erro": "lugares tem de ser um inteiro, 1 ou mais"}), 400
    return jsonify({"total": (ESPETACULOS[id]["preco"] or 0) * lugares})
''')
open(f, "w").write(t)
FIM
