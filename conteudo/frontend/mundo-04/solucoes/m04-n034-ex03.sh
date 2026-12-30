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
  <div class="salas">
    <p>Sala dos Quase</p>
    <p>Sala do Talvez</p>
    <p>Sala do Depois</p>
  </div>
</body>
</html>
FIM
cat > ~/site/estilo.css <<'FIM'
.salas {
  background-color: #fef3c7;
  display: flex;
  gap: 30px;
}
FIM
