cd /var/log/loja
jq -r 'select(.estado == 504) | .pedido' proxy.log | head -1
sort <(jq -r 'select(.msg | endswith(" trancada")) | .pedido' base.log) <(jq -r 'select(.msg | endswith("destrancada")) | .pedido' base.log) | uniq -u > ~/pedido.txt
cat ~/pedido.txt
