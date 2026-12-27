chmod 600 ~/.ssh/id_ed25519
scp -o StrictHostKeyChecking=accept-new ops@10.16.2.30:relatorio.txt .
