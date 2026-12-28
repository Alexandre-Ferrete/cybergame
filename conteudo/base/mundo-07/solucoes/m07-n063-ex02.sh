cat > ~/regra.toml <<'FIM'
titulo = "Alguem anda a experimentar contas"
por = "ip"
contar = "conta"
minimo = 8
janela_minutos = 60

[procura]
evento = "entrada_falhou"

[ignora]
# teste de seguranca autorizado
ip = ["10.0.3.5"]
FIM
vigia ~/regra.toml
