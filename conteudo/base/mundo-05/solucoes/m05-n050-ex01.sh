historico 'sum(rate(pedidos_total{codigo="500"}[1h])) / sum(rate(pedidos_total[1h]))' 144 | tail -60
historico versao_info 60
echo 2.2 > ~/versao.txt
