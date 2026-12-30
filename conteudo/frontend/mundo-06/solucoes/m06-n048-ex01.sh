cat > ~/site/app.js <<'FIM'
const campo = document.querySelector("#pessoas");
const total = document.querySelector("#total");

function calcula(evento) {
  evento.preventDefault();
  total.textContent = "Para " + campo.value + " pessoas.";
}

document.querySelector("form").addEventListener("submit", calcula);
FIM
