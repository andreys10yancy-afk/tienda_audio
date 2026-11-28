/* ============================================================
   Lógica del catálogo: consume la API y pinta Foundation grid
   ============================================================ */

const estado = {
  categoria: "",
  marca: "",
  search: "",
  precioMax: 2500000,
  destacado: false,
  ordering: "nombre",
  page: 1,
};

const $ = (selector) => document.querySelector(selector);
const grilla = $("#grilla-productos");

function paramsActuales() {
  const p = {
    ordering: estado.ordering,
    page: estado.page,
    precio_max: estado.precioMax,
  };
  if (estado.categoria) p.categoria = estado.categoria;
  if (estado.marca) p.marca = estado.marca;
  if (estado.search) p.search = estado.search;
  if (estado.destacado) p.destacado = "true";
  return p;
}

function dibujarCategorias(categorias) {
  const contenedor = $("#chips-categorias");
  contenedor.innerHTML = `
    <button class="chip${estado.categoria === "" ? " activo" : ""}" data-categoria="">
      <span class="emoji">🎛️</span> Todos
    </button>` + categorias.map((c) => `
    <button class="chip${estado.categoria === c.slug ? " activo" : ""}" data-categoria="${c.slug}">
      <span class="emoji">${c.icono}</span> ${c.nombre}
    </button>`).join("");

  contenedor.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      estado.categoria = chip.dataset.categoria;
      estado.page = 1;
      dibujarCategorias(categorias);
      cargarProductos();
    });
  });
}

function dibujarMarcas(marcas) {
  $("#lista-marcas").innerHTML = marcas.map((m) => `
    <label class="marca-item">
      <input type="radio" name="marca" value="${m.slug}"
             ${estado.marca === m.slug ? "checked" : ""}>
      ${m.nombre}
    </label>`).join("");

  document.querySelectorAll('input[name="marca"]').forEach((input) => {
    input.addEventListener("change", () => {
      estado.marca = estado.marca === input.value ? "" : input.value;
      estado.page = 1;
      if (estado.marca !== input.value) input.checked = false;
      cargarProductos();
    });
  });
}

function tarjeta(p) {
  const sinStock = !p.disponible;
  return `
    <div class="cell">
      <article class="card-producto">
        <div class="card-img">
          <img src="${p.imagen}" alt="${p.nombre}" loading="lazy">
          ${p.destacado ? '<span class="badge">Destacado</span>' : ""}
          ${sinStock ? '<span class="badge sin-stock">Agotado</span>' : ""}
        </div>
        <div class="card-body">
          <p class="card-marca">${p.marca.nombre}</p>
          <h3 class="card-titulo">${p.nombre}</h3>
          <p class="card-categoria">${p.categoria.icono} ${p.categoria.nombre}</p>
          <div class="card-precio">${formatoCOP(p.precio)}</div>
          <p class="card-stock">${sinStock ? "Sin unidades disponibles" : `${p.stock} en stock`}</p>
          <a class="button" href="detalle.html?id=${p.id}">Ver detalle</a>
        </div>
      </article>
    </div>`;
}

function actualizarPaginacion(data) {
  const caja = $("#paginacion");
  caja.hidden = data.count <= data.results.length && !data.next && !data.previous;
  $("#pagina-actual").textContent = `Página ${estado.page}`;
  $("#btn-anterior").disabled = !data.previous;
  $("#btn-siguiente").disabled = !data.next;
}

async function cargarProductos() {
  grilla.innerHTML = '<div class="cell"><div class="cargando">Consultando la API…</div></div>';
  $("#aviso").hidden = true;
  try {
    const data = await api.productos(paramsActuales());
    $("#contador").textContent = `${data.count} producto${data.count === 1 ? "" : "s"} encontrado${data.count === 1 ? "" : "s"}`;

    if (!data.results.length) {
      grilla.innerHTML = '<div class="cell"><div class="cargando">No hay productos con esos filtros. Prueba con otros.</div></div>';
    } else {
      grilla.innerHTML = data.results.map(tarjeta).join("");
    }
    actualizarPaginacion(data);
  } catch (error) {
    console.error(error);
    $("#aviso").hidden = false;
    $("#aviso").textContent = "No se pudo conectar con la API. Verifica que Django esté corriendo en http://localhost:8000.";
    grilla.innerHTML = '<div class="cell"><div class="cargando">Sin datos.</div></div>';
  }
}

async function inicializar() {
  $("#precio-max-label").textContent = formatoCOP(estado.precioMax);

  const paramsURL = new URLSearchParams(location.search);
  if (paramsURL.has("categoria")) estado.categoria = paramsURL.get("categoria");
  if (paramsURL.has("destacados")) estado.destacado = true;

  try {
    const [categorias, marcas] = await Promise.all([api.categorias(), api.marcas()]);
    dibujarCategorias(categorias.results || categorias);
    dibujarMarcas(marcas.results || marcas);
  } catch (error) {
    console.error(error);
    $("#chips-categorias").innerHTML = '<span class="cargando">No se pudieron cargar las categorías.</span>';
    $("#lista-marcas").innerHTML = '<span class="cargando">Sin datos.</span>';
  }

  await cargarProductos();
}

// --- Eventos ---
let temporizadorBusqueda;
$("#buscar").addEventListener("input", (e) => {
  clearTimeout(temporizadorBusqueda);
  temporizadorBusqueda = setTimeout(() => {
    estado.search = e.target.value.trim();
    estado.page = 1;
    cargarProductos();
  }, 350);
});

$("#ordenar").addEventListener("change", (e) => {
  estado.ordering = e.target.value;
  estado.page = 1;
  cargarProductos();
});

$("#precio-max").addEventListener("input", (e) => {
  estado.precioMax = Number(e.target.value);
  $("#precio-max-label").textContent = formatoCOP(estado.precioMax);
});

$("#precio-max").addEventListener("change", () => {
  estado.page = 1;
  cargarProductos();
});

$("#solo-destacados").addEventListener("change", (e) => {
  estado.destacado = e.target.checked;
  estado.page = 1;
  cargarProductos();
});

$("#btn-destacados").addEventListener("click", () => {
  estado.destacado = true;
  estado.categoria = "";
  estado.page = 1;
  $("#solo-destacados").checked = true;
  dibujarCategorias(document.querySelectorAll("#chips-categorias .chip"));
  cargarProductos();
  $("#catalogo").scrollIntoView({ behavior: "smooth" });
});

$("#limpiar-filtros").addEventListener("click", () => {
  estado.categoria = "";
  estado.marca = "";
  estado.search = "";
  estado.precioMax = 2500000;
  estado.destacado = false;
  estado.ordering = "nombre";
  estado.page = 1;
  $("#buscar").value = "";
  $("#ordenar").value = "nombre";
  $("#precio-max").value = 2500000;
  $("#precio-max-label").textContent = formatoCOP(2500000);
  $("#solo-destacados").checked = false;
  document.querySelectorAll('input[name="marca"]').forEach((i) => (i.checked = false));
  inicializar();
});

$("#btn-anterior").addEventListener("click", () => {
  if (estado.page > 1) { estado.page -= 1; cargarProductos(); }
});
$("#btn-siguiente").addEventListener("click", () => {
  estado.page += 1;
  cargarProductos();
});

inicializar();
