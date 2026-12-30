cat > ~/site/app.js <<'FIM'
let vistas = JSON.parse(localStorage.getItem("vistas")) ?? [];
const lista = document.querySelector("ul");

function mostra() {
  lista.replaceChildren();
  for (const sala of vistas) {
    const li = document.createElement("li");
    li.textContent = sala;
    lista.append(li);
  }
}

function marca(evento) {
  const sala = evento.target.dataset.sala;
  if (vistas.includes(sala)) return;
  vistas.push(sala);
  localStorage.setItem("vistas", JSON.stringify(vistas));
  mostra();
}

for (const botao of document.querySelectorAll("button")) {
  botao.addEventListener("click", marca);
}
mostra();
FIM
