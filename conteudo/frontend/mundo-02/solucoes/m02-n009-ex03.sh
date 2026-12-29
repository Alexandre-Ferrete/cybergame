cat > ~/site/estilo.css <<'FIM'
:root {
  --fundo: #ffffff;
  --tinta: #1c1917;
  --ligacao: #9a3412;
}

@media (prefers-color-scheme: dark) {
  :root {
    --fundo: #1c1917;
    --tinta: #f5f5f4;
    --ligacao: #fcd34d;
  }
}

body {
  font-family: "Liberation Sans", Arial, sans-serif;
  margin: 24px;
  background-color: var(--fundo);
  color: var(--tinta);
}

a {
  color: var(--ligacao);
}
FIM
