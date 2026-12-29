python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    chamadas.append(request.get_json()["quem"])
    return jsonify({"total": len(chamadas)}), 201''', '''    with aviso:
        chamadas.append(request.get_json()["quem"])
        aviso.notify_all()
    return jsonify({"total": len(chamadas)}), 201''')
t = t.replace('''    return jsonify({"novas"''', '''    with aviso:
        aviso.wait_for(lambda: len(chamadas) > depois, timeout=5)
    return jsonify({"novas"''')
open(f, "w").write(t)
FIM
