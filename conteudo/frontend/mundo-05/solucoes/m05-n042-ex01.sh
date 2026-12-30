cat > ~/site/app.js <<'FIM'
let pessoas = 0;

function entra() {
  pessoas = pessoas + 1;
  document.querySelector("#conta").textContent = pessoas;
  if (pessoas >= 3) {
    document.querySelector("#aviso").textContent = "Sala cheia.";
  }
}

document.querySelector("button").addEventListener("click", entra);
FIM
