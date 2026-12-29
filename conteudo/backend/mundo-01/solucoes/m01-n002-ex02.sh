python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    LIVRES[dados["espetaculo"]] -=''', '''    lugares = dados.get("lugares")
    if not isinstance(lugares, int) or lugares < 1:
        return jsonify({"erro": "lugares tem de ser um inteiro, 1 ou mais"}), 400
    if dados.get("espetaculo") not in LIVRES:
        return jsonify({"erro": "espetáculo desconhecido"}), 404
    if lugares > LIVRES[dados["espetaculo"]]:
        return jsonify({"erro": "não há lugares que cheguem"}), 409
    LIVRES[dados["espetaculo"]] -=''')
open(f, "w").write(t)
FIM
