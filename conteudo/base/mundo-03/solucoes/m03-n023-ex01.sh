sudo sed -i 's|server 10.211.1.31:5000;|&\n    server 10.211.1.32:5000;\n    server 10.211.1.33:5000;|' /etc/nginx/conf.d/catalogo.conf
sudo nginx -t && sudo nginx -s reload
sleep 0.3
