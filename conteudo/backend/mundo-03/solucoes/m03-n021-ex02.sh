sed -i 's/SELECT livres FROM sessoes WHERE id = %s"/SELECT livres FROM sessoes WHERE id = %s FOR UPDATE"/' ~/api/app.py
