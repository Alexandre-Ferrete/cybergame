cat > ~/entrega.sh <<'FIM'
#!/bin/bash
set -euo pipefail
u="http://localhost:8081/site/$1/site.tar.gz"
t=$(mktemp -d)
curl -fsS -o "$t/site.tar.gz" "$u"
soma=$(curl -fsS "$u.sha256")
echo "$soma  $t/site.tar.gz" | sha256sum -c
mkdir -p "/srv/site/$1"
tar xzf "$t/site.tar.gz" -C "/srv/site/$1"
antes=$(readlink /srv/site/atual)
ln -sfn "/srv/site/$1" /srv/site/atual
if ! curl -fsS -m 3 http://localhost:8000/saude; then
  ln -sfn "$antes" /srv/site/atual
  echo "A $1 veio avariada: ficou a anterior."
  exit 1
fi
FIM
bash ~/entrega.sh 2.0
