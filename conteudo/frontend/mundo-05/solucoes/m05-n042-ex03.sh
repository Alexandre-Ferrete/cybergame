cat > ~/site/app.js <<'FIM'
let pessoas = 0;

function mostra() {
  document.querySelector("#conta").textContent = pessoas;
  if (pessoas >= 3) {
    document.querySelector("#aviso").textContent = "Sala cheia.";
  } else {
    document.querySelector("#aviso").textContent = "Pode entrar.";
  }
}

function entra() {
  pessoas = pessoas + 1;
  mostra();
}

function sai() {
  pessoas = pessoas - 1;
  mostra();
}

document.querySelector("#entrou").addEventListener("click", entra);
document.querySelector("#saiu").addEventListener("click", sai);
FIM
