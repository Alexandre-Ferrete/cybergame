cat > ~/site/app.js <<'FIM'
const botao = document.querySelector("button");

function acende() {
  document.querySelector("p").textContent = "A luz está acesa.";
}

botao.addEventListener("click", acende);
FIM
