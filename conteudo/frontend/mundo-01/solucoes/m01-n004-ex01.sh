python3 - <<'FIM'
import os
p = os.path.expanduser("~/site/index.html"); t = open(p).read()
for nome, extra in (("Nome", 'type="text"'), ("Email", 'type="email"'), ("Pessoas", 'type="number" min="1" max="10"')):
    b = nome.lower()
    t = t.replace(f'<input type="text" placeholder="{nome}">', f'<label for="{b}">{nome}</label> <input id="{b}" name="{b}" {extra} required>')
open(p, "w").write(t)
FIM
