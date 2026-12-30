cat > ~/site/app.js <<'FIM'
const pecas = ["Relógio", "Bule", "Sapato"];

document.querySelector("p").textContent = "Peça do dia: " + pecas[0];
FIM
