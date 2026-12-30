cat > ~/site/app.js <<'FIM'
const botao = document.querySelector("button");

function acende() {
  document.querySelector("p").textContent = "A luz está acesa.";
}

function apaga() {
  document.querySelector("p").textContent = "A luz está apagada.";
}

botao.addEventListener("click", acende);
FIM
