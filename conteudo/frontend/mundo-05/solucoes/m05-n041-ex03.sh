cat > ~/site/app.js <<'FIM'
let pessoas = 0;

function entra() {
  pessoas = pessoas + 1;
  document.querySelector("p").textContent = pessoas;
}

function sai() {
  pessoas = pessoas - 1;
  document.querySelector("p").textContent = pessoas;
}

document.querySelector("#entrou").addEventListener("click", entra);
document.querySelector("#saiu").addEventListener("click", sai);
FIM
