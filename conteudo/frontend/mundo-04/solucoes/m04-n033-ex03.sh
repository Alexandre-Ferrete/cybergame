cat > ~/site/index.html <<'FIM'
<!DOCTYPE html>
<html lang="pt">
<head>
  <meta charset="utf-8">
  <title>Museu do Quase</title>
  <link rel="stylesheet" href="estilo.css">
</head>
<body>
  <h1>Museu do Quase</h1>
  <p>Inventos que quase mudaram o mundo.</p>
  <p class="aviso">Hoje fecha às 16h.</p>
</body>
</html>
FIM
cat > ~/site/estilo.css <<'FIM'
.aviso {
  border: 2px solid #7c2d12;
  padding: 20px;
  margin: 40px;
}
FIM
