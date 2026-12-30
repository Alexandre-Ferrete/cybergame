cat > ~/site/app.js <<'FIM'
const sala = document.querySelector("#sala");
const conta = document.querySelector("#conta");
const aviso = document.querySelector("#aviso");
let pecas = [];

const lista = document.querySelector("ul");

function mostra(quais) {
  lista.replaceChildren();
  if (quais.length === 1) {
    conta.textContent = "1 peça";
  } else {
    conta.textContent = quais.length + " peças";
  }
  for (const peca of quais) {
    const li = document.createElement("li");
    li.textContent = peca.nome;
    lista.append(li);
  }
}

function escolhe() {
  if (sala.value === "Todas") {
    mostra(pecas);
  } else {
    mostra(pecas.filter((p) => p.sala === sala.value));
  }
}

async function carrega() {
  try {
    const resposta = await fetch("dados/pecas.json");
    if (!resposta.ok) throw new Error(resposta.status);
    pecas = await resposta.json();
    escolhe();
  } catch (erro) {
    console.log(erro);
    aviso.textContent = "A lista não chegou.";
  }
}

sala.addEventListener("change", escolhe);
carrega();
FIM
