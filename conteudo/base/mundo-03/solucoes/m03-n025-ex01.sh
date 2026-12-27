sudo pkill -f 'http.server.* 80'
sudo sed -i 's/127.0.0.1:80/80/' /etc/nginx/conf.d/feira.conf
sudo nginx; sleep 0.3
