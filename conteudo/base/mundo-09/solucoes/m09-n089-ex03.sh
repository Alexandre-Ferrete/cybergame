python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'envoy.yaml'
t = p.read_text()
e = ' ' * 24
a = e + '- match: {prefix: /}\n'
p.write_text(t.replace(a, e + '- match: {prefix: /pesquisa}\n' + e + '  route: {cluster: novo}\n' + e + '- match: {prefix: /capas}\n' + e + '  route: {weighted_clusters: {clusters: [{name: velho, weight: 90}, {name: novo, weight: 10}]}}\n' + a))
FIM
liga-envoy
curl localhost:8000/pesquisa
