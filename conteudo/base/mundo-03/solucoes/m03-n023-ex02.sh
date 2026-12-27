for i in 1 2 3; do curl -s http://10.212.1.3$i:5000/livros; done
sudo sed -i 's|proxy_pass .*;|&\n        proxy_next_upstream error timeout http_500;|' /etc/nginx/conf.d/catalogo.conf
sudo nginx -s reload
sleep 0.3
