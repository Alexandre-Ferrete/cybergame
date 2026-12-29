python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/agenda.py"); t = open(f).read()
t = t.replace('''time.time()."""
    envia(carta)''', '''time.time()."""
    r.zadd("agenda", {carta: hora})''')
t = t.replace('''chegaram à hora."""
''', '''chegaram à hora."""
    for carta in r.zrangebyscore("agenda", 0, time.time()):
        if r.zrem("agenda", carta):
            envia(carta)
''')
open(f, "w").write(t)
FIM
