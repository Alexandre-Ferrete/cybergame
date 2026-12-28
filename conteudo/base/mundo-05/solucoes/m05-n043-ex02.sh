sed -i 's|expr: .*|expr: sum(rate(pedidos_total{codigo=~"5.."}[5m])) / sum(rate(pedidos_total[5m])) > 0.05|; s|        labels: .*|        for: 10m\n&|' ~/alertas.yml
promtool check rules ~/alertas.yml
