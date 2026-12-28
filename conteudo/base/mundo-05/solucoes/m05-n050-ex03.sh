cat > ~/alertas.yml <<'FIM'
groups:
  - name: copias
    rules:
      - alert: CopiaVelha
        expr: time() - copia_ultimo_sucesso_segundos > 26 * 3600 or absent(copia_ultimo_sucesso_segundos)
        labels: {severity: ticket}
FIM
promtool check rules ~/alertas.yml
