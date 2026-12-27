tar -tzf /srv/entregas/catalogo-2.0.tar.gz
sudo tar -xzf /srv/entregas/catalogo-2.0.tar.gz -C /srv/app
sudo chown -R app:app /srv/app/2.0
sudo ln -sfn /srv/app/2.0 /srv/app/atual
