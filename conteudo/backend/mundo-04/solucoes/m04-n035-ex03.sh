python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    if guardadas is None:
        guardadas = json.dumps(contas())
        memoria.set("contas", guardadas, ex=60)
''', '''    while guardadas is None:
        if memoria.set("contas:vez", "1", nx=True, ex=10):
            guardadas = memoria.get("contas")
            if guardadas is None:
                guardadas = json.dumps(contas())
                memoria.set("contas", guardadas, ex=60)
            memoria.delete("contas:vez")
        else:
            time.sleep(0.05)
            guardadas = memoria.get("contas")
''')
open(f, "w").write(t)
FIM
