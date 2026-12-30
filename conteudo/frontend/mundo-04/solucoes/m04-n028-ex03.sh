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
  <ul>
    <li>Sala dos Quase</li>
    <li>Sala do Talvez</li>
  </ul>
</body>
</html>
FIM
cat > ~/site/estilo.css <<'FIM'
h1 {
  color: green;
}

li {
  color: blue;
}
FIM
