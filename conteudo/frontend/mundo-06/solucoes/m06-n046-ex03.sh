cat > ~/site/app.js <<'FIM'
const pecas = [
  { nome: "Bule sem bico", sala: "Cave", ano: 1987 },
  { nome: "Sapato sem par", sala: "Sótão", ano: 1911 },
  { nome: "Escada de dois degraus", sala: "Cave", ano: 1954 },
];

const lista = document.querySelector("ul");

function mostra(quais) {
  lista.replaceChildren();
  for (const peca of quais) {
    const li = document.createElement("li");
    li.textContent = peca.nome;
    lista.append(li);
  }
}

mostra(pecas.filter((p) => p.sala === "Cave"));
FIM
