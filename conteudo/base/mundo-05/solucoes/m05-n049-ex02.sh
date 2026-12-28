python3 - <<'FIM'
import os
p = os.path.expanduser('~/montra.py'); s = open(p).read()
a = '        sugestoes = urlopen("http://127.0.0.1:8003/").read().decode()\n'
b = '        try:\n            sugestoes = urlopen("http://127.0.0.1:8003/", timeout=0.3).read().decode()\n        except Exception:\n            sugestoes = ""\n'
open(p, 'w').write(s.replace(a, b))
FIM
reinicia-montra
