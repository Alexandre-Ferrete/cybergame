scp -o StrictHostKeyChecking=accept-new -o 'ProxyCommand=ssh -o StrictHostKeyChecking=accept-new -W %h:%p ops@10.16.3.40' ops@10.16.3.60:cofre.txt .
