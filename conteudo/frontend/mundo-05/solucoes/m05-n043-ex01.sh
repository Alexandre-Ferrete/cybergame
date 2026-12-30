cat > ~/site/app.js <<'FIM'
const pecas = ["Bule", "Sapato", "Escada"];

document.querySelector("p").textContent = pecas.length + " peças";
FIM
