/* ============================================================
   Ficha de un producto (detalle.html?id=...)
   No depende de jQuery: usa DOM nativo y muestra cualquier error.
   ============================================================ */

const contenedorDetalle = document.getElementById("contenido-detalle");

function mostrarError(mensaje, detalle) {
  contenedorDetalle.innerHTML = `
    <div class="aviso">
      <strong>No se pudo cargar el producto.</strong><br>
      ${mensaje}
      ${detalle ? `<br><small style="opacity:.75">${detalle}</small>` : ""}
      <br><br><a href="index.html" class="button hollow button-small">← Volver al catálogo</a>
    </div>`;
}

// Si ocurre cualquier error de JavaScript, se ve en pantalla en vez de
// dejar el mensaje "Cargando…" colgado.
window.addEventListener("error", (evento) => {
  mostrarError("Error de JavaScript en la página.", evento.message);
});

function fila(etiqueta, valor) {
  if (!valor || valor === "—") return "";
  return `<tr><th>${etiqueta}</th><td>${valor}</td></tr>`;
}

async function cargarDetalle() {
  try {
    const id = new URLSearchParams(location.search).get("id");

    if (!id) {
      mostrarError("No se indicó un producto en la URL.");
      return;
    }

    const p = await api.producto(id);
    document.title = `${p.nombre} | SONORA`;

    const especificaciones = [
      fila("Marca", p.marca.nombre),
      fila("Categoría", p.categoria.nombre),
      fila("Potencia", p.potencia_w),
      fila("Impedancia", p.impedancia_ohm),
      fila("Conectividad", p.conectividad),
      fila("Referencia", p.slug),
    ].join("");

    contenedorDetalle.innerHTML = `
      <nav class="migas"><a href="index.html">Catálogo</a> / ${p.categoria.nombre} / ${p.nombre}</nav>
      <div class="grid-x grid-margin-x">
        <div class="cell medium-6">
          <div class="detalle-img">
            <img src="${p.imagen}" alt="${p.nombre}">
          </div>
        </div>
        <div class="cell medium-6">
          <p class="card-marca">${p.marca.nombre}${p.marca.pais ? " · " + p.marca.pais : ""}</p>
          <h1 class="detalle-titulo">${p.nombre}</h1>
          <span class="estado ${p.disponible ? "ok" : "no"}">
            ${p.disponible ? `● Disponible (${p.stock} en stock)` : "● Agotado"}
          </span>
          <div class="detalle-precio">${formatoCOP(p.precio)}</div>
          <p class="detalle-desc">${p.descripcion || "Equipo de audio seleccionado para estudio y escucha exigente."}</p>
          <h3>Especificaciones técnicas</h3>
          <table class="especs"><tbody>${especificaciones}</tbody></table>
          <a href="index.html" class="button hollow">← Seguir explorando</a>
        </div>
      </div>`;
  } catch (error) {
    console.error(error);
    mostrarError(
      "Verifica que Django esté corriendo en http://127.0.0.1:8000 y que el ID exista.",
      error.message
    );
  }
}

cargarDetalle();
