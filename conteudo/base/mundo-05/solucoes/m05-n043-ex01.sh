cat > ~/alertas.yml <<'FIM'
groups:
  - name: biblioteca
    rules:
      - alert: CatalogoEmBaixo
        expr: up{job="catalogo"} == 0
        for: 5m
        labels: {severity: page}
FIM
promtool check rules ~/alertas.yml
