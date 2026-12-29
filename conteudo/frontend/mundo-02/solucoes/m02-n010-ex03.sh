cat >> ~/site/estilo.css <<'FIM'

.cartaz {
  max-width: 900px;
  margin: 0 auto;
}

.cartaz img {
  max-width: 100%;
  height: auto;
}

.cartaz h1 {
  font-size: 2.5rem;
}

@media (min-width: 700px) {
  .cartaz {
    display: grid;
    grid-template-columns: 40% 1fr;
    gap: 32px;
  }
}
FIM
