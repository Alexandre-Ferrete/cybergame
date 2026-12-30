cat > ~/site/app.js <<'FIM'
function abre() {
  document.querySelector("p").textContent = "Aberto até às seis.";
}

abre();
FIM
