cat > ~/site/app.js <<'FIM'
const pecas = ["Bule", "Sapato", "Escada"];
const lista = document.querySelector("ul");

for (const peca of pecas) {
  const li = document.createElement("li");
  li.textContent = peca;
  lista.append(li);
}
FIM
