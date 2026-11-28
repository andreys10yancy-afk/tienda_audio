/* ============================================================
   Cliente de la API REST (Django corre en localhost:8000)
   ============================================================ */

// Se usa 127.0.0.1 en vez de "localhost" porque en Fedora éste resuelve
// primero a IPv6 (::1) y el servidor de Django escucha en IPv4.
const API_BASE = "http://127.0.0.1:8000/api";

async function pedir(ruta, parametros = {}) {
  // Abrir el HTML con doble clic (file://) bloquea el fetch por CORS.
  if (location.protocol === "file:") {
    throw new Error("Abre el frontend con: python3 -m http.server 5500 y entra a http://localhost:5500");
  }

  const url = new URL(API_BASE + ruta);
  Object.entries(parametros).forEach(([clave, valor]) => {
    if (valor !== "" && valor !== null && valor !== undefined) {
      url.searchParams.set(clave, valor);
    }
  });

  const respuesta = await fetch(url);
  if (!respuesta.ok) {
    throw new Error(`Error ${respuesta.status} al consultar ${ruta}`);
  }
  return respuesta.json();
}

const api = {
  productos: (params) => pedir("/productos/", params),
  producto: (id) => pedir(`/productos/${id}/`),
  destacados: () => pedir("/productos/destacados/"),
  categorias: () => pedir("/categorias/"),
  marcas: () => pedir("/marcas/"),
};

function formatoCOP(valor) {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(Number(valor));
}
