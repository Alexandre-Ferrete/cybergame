cd ~/projeto
cat > publica.sh <<'FIM'
#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
./constroi.sh
curl -fsS -T site.tar.gz "http://localhost:8081/site/$1/site.tar.gz"
FIM
cat > instala.sh <<'FIM'
#!/bin/bash
set -euo pipefail
d=$(mktemp -d)
u="http://localhost:8081/site/$1/site.tar.gz"
curl -fsS -o "$d/site.tar.gz" "$u"
soma=$(curl -fsS "$u.sha256")
echo "$soma  $d/site.tar.gz" | sha256sum -c
cp "$d/site.tar.gz" "/srv/$2/site.tar.gz"
FIM
bash publica.sh 1.0.0
bash instala.sh 1.0.0 teste
bash instala.sh 1.0.0 producao
