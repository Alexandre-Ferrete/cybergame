sed -i 's#href="estilo.css"#href="css/estilo.css"#' ~/site/index.html
cat >> ~/site/css/estilo.css <<'FIM'

h1 {
  color: #7c2d12;
}

.aviso {
  background-color: #fef3c7;
  font-weight: bold;
}
FIM
