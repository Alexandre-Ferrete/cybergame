lsof /srv/catalogo/livros.db
kill $(lsof -t -c leitor -a /srv/catalogo/livros.db)
