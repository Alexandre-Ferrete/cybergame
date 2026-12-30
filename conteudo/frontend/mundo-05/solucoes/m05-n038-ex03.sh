cat > ~/site/app.js <<'FIM'
function anuncia(nome) {
  document.querySelector("p").textContent = "Hoje: " + nome;
}

anuncia("Bule sem bico");
FIM
