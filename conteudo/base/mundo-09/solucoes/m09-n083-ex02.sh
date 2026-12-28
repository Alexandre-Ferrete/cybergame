cat > ~/origens.toml <<'FIM'
[[origem]]
nome = "casa"
so = ["nabos-*"]

[[origem]]
nome = "internet"
exceto = ["nabos-*"]
FIM
pacotes ~/origens.toml nabos-datas nabos-multas flask
