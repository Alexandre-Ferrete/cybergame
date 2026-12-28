echo 'sum(rate(pedidos_total{codigo=~"5.."}[10s])) / sum(rate(pedidos_total[10s]))' > ~/erros.promql
consulta -f ~/erros.promql
