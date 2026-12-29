cat > ~/publica.sh <<'FIM'
#!/bin/bash
nova=~/versoes/$1
antes=$(readlink ~/atual)
if [ ! -d "$nova" ]; then
  echo "não há a versão $1" >&2
  exit 1
fi
ln -sfn "$nova" ~/atual
if ! ~/atual/saude; then
  ln -sfn "$antes" ~/atual
  echo "voltei à versão de antes" >&2
  exit 1
fi
FIM
