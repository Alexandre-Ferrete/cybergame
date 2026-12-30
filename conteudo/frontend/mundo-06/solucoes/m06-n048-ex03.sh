cat > ~/site/app.js <<'FIM'
const campo = document.querySelector("#pessoas");
const total = document.querySelector("#total");

function calcula(evento) {
  evento.preventDefault();
  const pessoas = Number(campo.value);
  const conta = pessoas * 5 + 1;
  total.textContent = "Total: " + conta + " euros";
}

document.querySelector("form").addEventListener("submit", calcula);
FIM
