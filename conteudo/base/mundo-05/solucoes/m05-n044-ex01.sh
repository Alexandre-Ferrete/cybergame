jq -r 'select(.nivel == "erro" and (.hora | startswith("2026-03-14T15"))) | .causa' ~/catalogo.log | sort | uniq -c | sort -rn
echo base_lenta > ~/causa.txt
