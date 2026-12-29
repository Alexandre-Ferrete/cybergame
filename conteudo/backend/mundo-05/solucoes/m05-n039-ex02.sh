cat > ~/site/entrega.sh <<'FIM'
#!/bin/bash
set -e
cd "$(dirname "$0")"
pytest -q
mkdir -p pacotes
tar czf pacotes/site-$(git rev-parse --short HEAD).tar.gz app.py
FIM
