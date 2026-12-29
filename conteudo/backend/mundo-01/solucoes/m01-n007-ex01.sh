python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    return jsonify(CARTAZ)
''', '''    r = jsonify(CARTAZ)
    r.add_etag()
    return r.make_conditional(request)
''')
open(f, "w").write(t)
FIM
