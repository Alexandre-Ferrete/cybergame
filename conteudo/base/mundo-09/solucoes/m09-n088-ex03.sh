consul intention create -allow site multas
consul intention create -allow app multas
consul intention create -deny '*' multas
sleep 1
curl -m 2 localhost:9003
