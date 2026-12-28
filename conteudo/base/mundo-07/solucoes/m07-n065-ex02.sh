sed -i 's/"dentro"/"fora"/' ~/regra.toml
printf '\n[ignora]\ndestino = "198.51.100.8"\n' >> ~/regra.toml
vigia ~/regra.toml
