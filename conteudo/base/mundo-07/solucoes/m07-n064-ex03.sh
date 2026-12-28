jq -r 'select(.metodo == "POST" and (.site | endswith("renovar-senha.test"))) | .conta' ~/proxy.jsonl > ~/entregaram.txt
