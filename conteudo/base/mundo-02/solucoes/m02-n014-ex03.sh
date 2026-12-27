curl https://catalogo.biblioteca.test
openssl x509 -in ~/ca-biblioteca.crt -noout -subject -dates
sudo cp ~/ca-biblioteca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
