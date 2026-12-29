python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    return json.loads(pergunta(prompt))["categoria"]
''', '''    for tentativa in range(2):
        try:
            categoria = json.loads(pergunta(prompt))["categoria"]
        except (ValueError, KeyError, TypeError, OSError):
            continue
        if categoria in CATEGORIAS:
            return categoria
    return "outro"
''')
open(f, "w").write(t)
FIM
