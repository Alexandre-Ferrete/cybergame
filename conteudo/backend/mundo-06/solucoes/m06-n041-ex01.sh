python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a = t.index("    pecas = []")
t = t[:a] + '''    ids = ",".join(str(id) for id in PROGRAMA)
    por_id = {p["id"]: p for p in pede(f"/pecas?ids={ids}")}
    return jsonify([por_id[id] for id in PROGRAMA])
'''
open(f, "w").write(t)
FIM
