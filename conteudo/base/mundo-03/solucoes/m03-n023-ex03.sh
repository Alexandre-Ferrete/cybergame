sudo sed -i -e 's|10.213.1.31:5000|& weight=3|' -e 's|10.213.1.33:5000|& down|' /etc/nginx/conf.d/catalogo.conf
sudo nginx -s reload
sleep 0.3
