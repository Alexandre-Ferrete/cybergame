sudo pkill -f 'http.server.* 80'; sleep 0.3; sudo nginx
sudo sed -i 's/127.0.0.1:80/80/' /etc/nginx/conf.d/feira.conf
sudo nginx -s stop; sleep 0.5; sudo nginx; sleep 0.3
