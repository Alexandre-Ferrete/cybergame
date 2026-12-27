traceroute -n -w 1 -m 8 10.172.90.10
traceroute -n -w 1 -m 8 10.172.90.10 | grep -o '10\.172\.[0-9.]*' | tail -n 1 > ~/ultimo.txt
