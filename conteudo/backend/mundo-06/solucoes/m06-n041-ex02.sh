python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    return jsonify({"codigo": codigo, "preco": 0})''', '''    try:
        raiz = ET.fromstring(envia(PEDIDO.format(codigo=codigo)))
    except urllib.error.URLError:
        return jsonify({"erro": "a bilheteira nacional não respondeu"}), 502
    preco = raiz.find(".//{urn:bilheteira-nacional}Preco")
    if preco is None:
        return jsonify({"erro": "a bilheteira nacional recusou"}), 502
    return jsonify({"codigo": codigo, "preco": float(preco.text)})''')
open(f, "w").write(t)
FIM
