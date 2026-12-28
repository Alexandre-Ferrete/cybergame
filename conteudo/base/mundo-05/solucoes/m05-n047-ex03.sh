cat > ~/alertas.yml <<'FIM'
groups:
  - name: slo
    rules:
      - alert: GastaDepressa
        expr: |
          sum(rate(pedidos_total{codigo=~"5.."}[1h])) / sum(rate(pedidos_total[1h])) > 14.4 * 0.001
          and
          sum(rate(pedidos_total{codigo=~"5.."}[5m])) / sum(rate(pedidos_total[5m])) > 14.4 * 0.001
        labels: {severity: page}
FIM
promtool check rules ~/alertas.yml
