sudo sed -i 's/listen 80;/listen 8080;/' /etc/nginx/conf.d/site.conf; sudo nginx -s reload; sleep 1
