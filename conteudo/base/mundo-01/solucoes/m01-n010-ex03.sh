cat > ~/erros.sh <<'FIM'
#!/bin/bash
codigo=0
for f in "$1"/*.log; do
  n=$(grep -c ERRO "$f")
  echo "$(basename "$f"): $n"
  if [ "$n" -gt 0 ]; then codigo=1; fi
done
exit $codigo
FIM
chmod +x ~/erros.sh
