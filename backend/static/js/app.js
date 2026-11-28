/* ==========================================================================
   SONORA · Interacciones del sitio
   JavaScript sin dependencias (jQuery solo lo usa Foundation).
   ========================================================================== */

(function () {
  "use strict";

  var CLAVE_TEMA = "sonora-tema";

  /* ---------------------------------------------------------------- Tema */

  function aplicarIconoTema() {
    var boton = document.getElementById("tema-toggle");
    if (!boton) return;
    var oscuro = document.documentElement.getAttribute("data-theme") === "dark";
    var icono = boton.querySelector(".icono-tema");
    if (icono) icono.textContent = oscuro ? "☀" : "◐";
    boton.setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
    boton.setAttribute("title", oscuro ? "Modo claro" : "Modo oscuro");
  }

  function alternarTema() {
    var actual = document.documentElement.getAttribute("data-theme") || "light";
    var nuevo = actual === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", nuevo);
    try {
      localStorage.setItem(CLAVE_TEMA, nuevo);
    } catch (e) {
      /* almacenamiento no disponible */
    }
    aplicarIconoTema();
  }

  /* ------------------------------------------------------- Menú móvil */

  function configurarMenu() {
    var boton = document.getElementById("nav-toggle");
    var enlaces = document.getElementById("nav-links");
    if (!boton || !enlaces) return;

    boton.addEventListener("click", function () {
      var abierto = enlaces.classList.toggle("abierto");
      boton.setAttribute("aria-expanded", abierto ? "true" : "false");
      boton.setAttribute("aria-label", abierto ? "Cerrar menú" : "Abrir menú");
    });
  }

  /* ------------------------------------------------------ Galería */

  function configurarGaleria() {
    var principal = document.getElementById("imagen-principal");
    var miniaturas = document.querySelectorAll(".miniatura");
    if (!principal || !miniaturas.length) return;

    miniaturas.forEach(function (miniatura) {
      miniatura.addEventListener("click", function () {
        miniaturas.forEach(function (otra) {
          otra.classList.remove("activa");
        });
        miniatura.classList.add("activa");
        principal.src = miniatura.getAttribute("data-imagen");
        var alt = miniatura.getAttribute("data-alt");
        if (alt) principal.alt = alt;
      });
    });
  }

  /* ------------------------------------------------------ Checkout */

  function soloDigitos(valor) {
    return (valor || "").replace(/\D+/g, "");
  }

  function configurarCheckout() {
    var radios = document.querySelectorAll('input[name="metodo_pago"]');
    var bloque = document.getElementById("datos-tarjeta");
    if (!radios.length || !bloque) return;

    function actualizar() {
      var seleccionado = document.querySelector('input[name="metodo_pago"]:checked');
      var esTarjeta = seleccionado && seleccionado.value === "tarjeta";
      bloque.style.display = esTarjeta ? "" : "none";
    }

    radios.forEach(function (radio) {
      radio.addEventListener("change", actualizar);
    });
    actualizar();

    var numero = document.getElementById("id_numero_tarjeta");
    if (numero) {
      numero.addEventListener("input", function () {
        var digitos = soloDigitos(numero.value).slice(0, 19);
        numero.value = digitos.replace(/(.{4})/g, "$1 ").trim();
      });
    }

    var vencimiento = document.getElementById("id_vencimiento");
    if (vencimiento) {
      vencimiento.addEventListener("input", function () {
        var digitos = soloDigitos(vencimiento.value).slice(0, 4);
        vencimiento.value = digitos.length > 2 ? digitos.slice(0, 2) + "/" + digitos.slice(2) : digitos;
      });
    }

    var cvv = document.getElementById("id_cvv");
    if (cvv) {
      cvv.addEventListener("input", function () {
        cvv.value = soloDigitos(cvv.value).slice(0, 4);
      });
    }
  }

  /* -------------------------------------------------- Mensajes flash */

  function configurarMensajes() {
    var cerrar = document.querySelectorAll("[data-close]");
    cerrar.forEach(function (boton) {
      boton.addEventListener("click", function () {
        var contenedor = boton.closest(".callout");
        if (contenedor) contenedor.remove();
      });
    });
  }

  /* ------------------------------------------------ Envío de filtros */

  function configurarFiltros() {
    var panel = document.querySelector(".filtros-panel");
    if (!panel) return;
    var selects = panel.querySelectorAll("select");
    selects.forEach(function (select) {
      select.addEventListener("change", function () {
        if (panel.requestSubmit) panel.requestSubmit();
        else panel.submit();
      });
    });
  }

  /* ------------------------------------------------------ Arranque */

  document.addEventListener("DOMContentLoaded", function () {
    aplicarIconoTema();
    var botonTema = document.getElementById("tema-toggle");
    if (botonTema) botonTema.addEventListener("click", alternarTema);

    configurarMenu();
    configurarGaleria();
    configurarCheckout();
    configurarMensajes();
    configurarFiltros();

    if (window.jQuery && window.jQuery.fn && window.jQuery.fn.foundation) {
      window.jQuery(document).foundation();
    }
  });
})();
