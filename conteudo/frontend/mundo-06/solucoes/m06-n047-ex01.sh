cat > ~/site/app.js <<'FIM'
const campo = document.querySelector("input");

function mudou() {
  document.querySelector("p").textContent = "Procuras: " + campo.value;
}

campo.addEventListener("input", mudou);
FIM
