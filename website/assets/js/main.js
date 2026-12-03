/* Rahis Trading — Shared UI Interactions */
(function () {
  // Sticky header elevation
  const header = document.querySelector(".site-header");
  if (header) {
    const onScroll = () => {
      header.classList.toggle("is-scrolled", window.scrollY > 10);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  // Mobile navigation drawer
  const toggleBtn = document.querySelector("[data-menu-toggle]");
  const drawer = document.querySelector("[data-mobile-drawer]");
  if (toggleBtn && drawer) {
    toggleBtn.addEventListener("click", () => {
      const open = drawer.classList.toggle("is-open");
      toggleBtn.setAttribute("aria-expanded", String(open));
    });
  }

  // Image lightbox modal
  const lightbox = document.getElementById("image-lightbox");
  const lightboxImg = document.getElementById("lightbox-img");
  const lightboxCap = document.getElementById("lightbox-caption");

  window.openLightbox = function (src, caption) {
    if (!lightbox || !lightboxImg) return;
    lightboxImg.src = src;
    lightboxImg.alt = caption || "Rahis Trading Equipment";
    if (lightboxCap) lightboxCap.textContent = caption || "";
    lightbox.classList.add("is-open");
    document.body.style.overflow = "hidden";
  };

  window.closeModals = function () {
    document.querySelectorAll(".modal-backdrop.is-open").forEach((m) => {
      m.classList.remove("is-open");
    });
    document.body.style.overflow = "";
  };

  document.addEventListener("click", (e) => {
    if (e.target.matches("[data-modal-close]") || e.target.classList.contains("modal-backdrop")) {
      window.closeModals();
    }
    const lbTrigger = e.target.closest("[data-lightbox-src]");
    if (lbTrigger) {
      e.preventDefault();
      window.openLightbox(
        lbTrigger.getAttribute("data-lightbox-src"),
        lbTrigger.getAttribute("data-lightbox-caption") || ""
      );
    }
    const quoteTrigger = e.target.closest("[data-quote-product]");
    if (quoteTrigger) {
      e.preventDefault();
      window.openQuoteModal(quoteTrigger.getAttribute("data-quote-product"));
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") window.closeModals();
  });

  // Quick Quote Modal (used on Products page & nav CTA)
  const quoteModal = document.getElementById("quote-modal");
  const quoteProductInput = document.getElementById("modal-product");
  const quoteWaLink = document.getElementById("modal-wa-link");

  window.openQuoteModal = function (productName) {
    if (!quoteModal) {
      window.location.href = "contact-us.html" + (productName ? "?product=" + encodeURIComponent(productName) : "");
      return;
    }
    if (quoteProductInput) {
      quoteProductInput.value = productName || "";
    }
    if (quoteWaLink) {
      const msg = productName
        ? `Hello Rahis Trading, I would like a quote for: ${productName}`
        : "Hello Rahis Trading, I would like to request a quote for commercial kitchen equipment.";
      quoteWaLink.href = `https://wa.me/97477134533?text=${encodeURIComponent(msg)}`;
    }
    quoteModal.classList.add("is-open");
    document.body.style.overflow = "hidden";
  };

  // Pre-fill contact page product query param if present
  const params = new URLSearchParams(window.location.search);
  const prefillProduct = params.get("product");
  const msgField = document.getElementById("contact-message");
  if (prefillProduct && msgField && !msgField.value) {
    msgField.value = `Hello Rahis Trading,\n\nI would like to request a quote for: ${prefillProduct}.\n\nPlease share dimensions, customization options, and lead time.`;
  }
})();
