sudo ss -ltnp
curl -s http://127.0.0.1:5050/livros
sudo sed -i 's/:5000/:5050/' /etc/nginx/conf.d/biblioteca.conf
sudo nginx -s reload
sleep 0.3
