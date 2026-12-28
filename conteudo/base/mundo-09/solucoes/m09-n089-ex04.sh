python3 - <<'FIM'
from pathlib import Path
p = Path.home() / 'envoy.yaml'
t = p.read_text()
t = t.replace('route: {cluster: capas}', 'route: {cluster: capas, timeout: 2s, retry_policy: {retry_on: 5xx, num_retries: 2}}')
t = t.replace('    - name: capas\n', '    - name: capas\n      outlier_detection: {consecutive_5xx: 3, base_ejection_time: 30s, max_ejection_percent: 50}\n')
p.write_text(t)
FIM
liga-envoy
curl localhost:8000/capas/a.jpg
