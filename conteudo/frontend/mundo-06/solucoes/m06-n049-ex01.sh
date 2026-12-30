cat > ~/site/app.js <<'FIM'
const lista = document.querySelector("ul");

function mostra(quais) {
  lista.replaceChildren();
  for (const peca of quais) {
    const li = document.createElement("li");
    li.textContent = peca.nome;
    lista.append(li);
  }
}

async function carrega() {
  const resposta = await fetch("dados/pecas.json");
  const pecas = await resposta.json();
  mostra(pecas);
}

carrega();
FIM
