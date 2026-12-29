cat > /tmp/corpo <<'FIM'
<body>
  <header>
    <h1>Museu do Quase</h1>
  </header>
  <nav>
    <a href="#pecas">Peças</a>
    <a href="#morada">Morada</a>
  </nav>
  <main id="pecas">
    <article>
      <h2>Relógio sem um ponteiro</h2>
      <p>Certo nas horas. Nos minutos, confie em si.</p>
    </article>
    <article>
      <h2>Escada de dois degraus</h2>
      <p>Para chegar quase lá acima.</p>
    </article>
  </main>
  <footer id="morada">
    <p>Rua do Engano, 3</p>
  </footer>
</body>
</html>
FIM
sed -i '/<body>/,$d' ~/site/index.html; cat /tmp/corpo >> ~/site/index.html
