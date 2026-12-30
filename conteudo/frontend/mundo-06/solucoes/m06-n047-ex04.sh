cat > ~/site/app.js <<'FIM'
const pecas = [
  { nome: "Bule sem bico", sala: "Cave", ano: 1987 },
  { nome: "Sapato sem par", sala: "Sótão", ano: 1911 },
  { nome: "Escada de dois degraus", sala: "Cave", ano: 1954 },
];

const campo = document.querySelector("input");
const aviso = document.querySelector("#aviso");
const lista = document.querySelector("ul");

function mostra(quais) {
  lista.replaceChildren();
  if (quais.length === 0) {
    aviso.textContent = "Nada com esse nome.";
  } else {
    aviso.textContent = "";
  }
  for (const peca of quais) {
    const li = document.createElement("li");
    li.textContent = peca.nome;
    lista.append(li);
  }
}

function procura() {
  const pedido = campo.value.toLowerCase();
  mostra(pecas.filter((p) => p.nome.toLowerCase().includes(pedido)));
}

campo.addEventListener("input", procura);
mostra(pecas);
FIM
