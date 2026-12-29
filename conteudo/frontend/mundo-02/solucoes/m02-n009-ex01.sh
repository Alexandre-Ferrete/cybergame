sed -i 's/repeat(3, 1fr)/1fr/' ~/site/estilo.css
cat >> ~/site/estilo.css <<'FIM'

@media (min-width: 480px) {
  .vitrina {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 760px) {
  .vitrina {
    grid-template-columns: repeat(3, 1fr);
  }
}
FIM
