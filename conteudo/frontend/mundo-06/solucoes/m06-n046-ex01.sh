cat > ~/site/app.js <<'FIM'
const pecas = [
  { nome: "Bule sem bico", sala: "Cave", ano: 1987 },
  { nome: "Sapato sem par", sala: "Sótão", ano: 1911 },
  { nome: "Escada de dois degraus", sala: "Cave", ano: 1954 },
];

const lista = document.querySelector("ul");

for (const peca of pecas) {
  const li = document.createElement("li");
  li.textContent = peca.nome + " (" + peca.sala + ")";
  lista.append(li);
}
FIM
