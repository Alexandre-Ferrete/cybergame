python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('    return "feito"\n', '''    return jsonify(reserva), 201, {"Location": f"/reservas/{reserva['id']}"}\n''')
open(f, "w").write(t)
FIM
