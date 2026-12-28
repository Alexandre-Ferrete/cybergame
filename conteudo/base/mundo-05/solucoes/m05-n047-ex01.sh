echo 'sum(increase(pedidos_total{codigo!~"5..",rota!="/saude"}[30d])) / sum(increase(pedidos_total{rota!="/saude"}[30d]))' > ~/slo.promql
consulta -f ~/slo.promql
