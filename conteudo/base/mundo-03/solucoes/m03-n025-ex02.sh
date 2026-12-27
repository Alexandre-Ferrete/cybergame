nmap -n -p 5000-6000 10.245.1.31 10.245.1.32
sudo sed -i 's/1.31:5000/1.31:5080/; s/1.32:5000/1.32:5090/' /etc/nginx/conf.d/catalogo.conf
sudo nginx -s reload
sleep 0.3
