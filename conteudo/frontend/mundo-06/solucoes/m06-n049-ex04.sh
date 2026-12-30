cat > ~/site/app.js <<'FIM'
const aviso = document.querySelector("#aviso");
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
  try {
    const resposta = await fetch("dados/pecas.json");
    if (!resposta.ok) {
      aviso.textContent = "A lista não chegou.";
      return;
    }
    const pecas = await resposta.json();
    mostra(pecas);
  } catch (erro) {
    console.log(erro);
    aviso.textContent = "A lista não chegou.";
  }
}

carrega();
FIM
