python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a, b = t.split("    total = int("); b = b.split("    return")[1]
open(f, "w").write(a + '    total = memoria.incr(f"visitas:{pagina}")\n    return' + b)
FIM
