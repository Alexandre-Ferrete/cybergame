cat > ~/site/app.js <<'FIM'
const campo = document.querySelector("#comentario");
const lista = document.querySelector("ul");

function deixa(evento) {
  evento.preventDefault();
  if (campo.value.trim() === "") return;
  const li = document.createElement("li");
  li.textContent = campo.value;
  lista.append(li);
  campo.value = "";
}

document.querySelector("form").addEventListener("submit", deixa);
FIM
