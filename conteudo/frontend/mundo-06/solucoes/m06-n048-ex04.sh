cat > ~/site/app.js <<'FIM'
const campo = document.querySelector("#pessoas");
const total = document.querySelector("#total");
const erro = document.querySelector("#erro");

function calcula(evento) {
  evento.preventDefault();
  const pessoas = Number(campo.value);
  const conta = pessoas * 5 + 1;
  if (pessoas < 1 || pessoas > 10) {
    erro.textContent = "Entre 1 e 10 pessoas.";
    total.textContent = "";
  } else {
    erro.textContent = "";
    total.textContent = "Total: " + conta + " euros";
  }
}

document.querySelector("form").addEventListener("submit", calcula);
FIM
