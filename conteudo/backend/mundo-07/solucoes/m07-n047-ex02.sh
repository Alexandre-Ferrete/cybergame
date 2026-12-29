python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("import traceback\n", "import uuid\n")
t = t.replace("    return traceback.format_exc(), 500\n", '''    if isinstance(erro, HTTPException):
        return erro
    numero = uuid.uuid4().hex[:8]
    app.logger.exception(numero)
    return jsonify({"erro": "algo correu mal do nosso lado", "numero": numero}), 500
''')
open(f, "w").write(t)
FIM
