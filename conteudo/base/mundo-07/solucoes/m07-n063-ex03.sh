jq -r '[.pai, .processo] | join(" > ")' ~/processos.jsonl | sort | uniq -c | sort -n | head -5
jq -r 'select(.pai == "escritor" and .processo == "consola") | .maquina' ~/processos.jsonl > ~/maquina.txt
