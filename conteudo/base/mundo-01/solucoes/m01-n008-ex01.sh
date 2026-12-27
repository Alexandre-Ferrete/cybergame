cat > ~/contar.sh <<'FIM'
#!/bin/bash
if [ ! -d "$1" ]; then
  echo "A pasta nao existe: $1" >&2
  exit 1
fi
find "$1" -maxdepth 1 -type f -name '*.txt' | wc -l
FIM
chmod +x ~/contar.sh
