python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'envoy.yaml'
t = p.read_text()
e = ' ' * 24
a = e + '- match: {prefix: /}\n'
p.write_text(t.replace(a, e + '- match: {prefix: /, headers: [{name: ":method", string_match: {exact: POST}}]}\n' + e + '  route: {cluster: multas, timeout: 3s}\n' + a))
FIM
liga-envoy
