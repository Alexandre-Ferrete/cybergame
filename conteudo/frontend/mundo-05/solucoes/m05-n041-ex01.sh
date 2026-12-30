cat > ~/site/app.js <<'FIM'
let pessoas = 0;

function entra() {
  pessoas = pessoas + 1;
  document.querySelector("p").textContent = pessoas;
}

document.querySelector("button").addEventListener("click", entra);
FIM
