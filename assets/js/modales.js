// Modales de las fichas: se abren con commandfor/command="show-modal" (Invoker Commands).
// Respaldos para navegadores que aún no soportan commandfor o closedby="any".
if (!("commandForElement" in HTMLButtonElement.prototype)) {
  import("https://esm.run/invokers-polyfill");
}

if (!("closedBy" in HTMLDialogElement.prototype)) {
  document.addEventListener("click", (evento) => {
    const dialogo = evento.target;
    if (!(dialogo instanceof HTMLDialogElement) || !dialogo.open) return;
    const caja = dialogo.getBoundingClientRect();
    const fuera =
      evento.clientX < caja.left || evento.clientX > caja.right ||
      evento.clientY < caja.top || evento.clientY > caja.bottom;
    if (fuera) dialogo.close();
  });
}
