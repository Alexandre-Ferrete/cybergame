for u in $(cat ~/enderecos.txt); do
  c=$(curl -s -o /dev/null -w '%{http_code}' "$u")
  if [ "$c" = 404 ]; then echo "$u"; fi
done > ~/partidas.txt
