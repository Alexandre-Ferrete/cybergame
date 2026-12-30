cat > ~/site/app.ts <<'FIM'
const total = document.createElement("p");
document.body.append(total);

const campo = document.querySelector<HTMLInputElement>("#pessoas");

if (campo) {
  campo.addEventListener("input", () => {
    total.textContent = "Total: " + Number(campo.value) * 5 + " euros";
  });
}
FIM
sleep 1        # o app.js nasce a seguir
