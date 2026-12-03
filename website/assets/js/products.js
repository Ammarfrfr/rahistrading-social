/* Rahis Trading — Complete 30-Product Catalog (migrated from rahistrading.com/our-products/) */
(function () {
  const PRODUCTS = [
    // Exhaust Systems
    {
      name: "Industrial Kitchen Hood",
      category: "exhaust",
      categoryLabel: "Exhaust System",
      image: "assets/images/01-Industrail-Kitchen-Hood.jpg",
      desc: "Heavy-duty rust-resistant stainless steel commercial kitchen canopy hood with grease baffle filters."
    },
    {
      name: "GI Exhaust Duct",
      category: "exhaust",
      categoryLabel: "Exhaust System",
      image: "assets/images/02-GI-Exhaust-Duct.jpg",
      desc: "Custom-fabricated galvanized iron exhaust ducting engineered for efficient smoke extraction."
    },
    {
      name: "Axial Roof Fan",
      category: "exhaust",
      categoryLabel: "Exhaust System",
      image: "assets/images/03-Axial-Roof-Fan.jpg",
      desc: "High-airflow axial roof exhaust fan built for continuous commercial kitchen ventilation."
    },
    {
      name: "Centrifugal Roof Fan",
      category: "exhaust",
      categoryLabel: "Exhaust System",
      image: "assets/images/04-Centrifugal-Roof-Fan.jpg",
      desc: "Weather-protected rooftop centrifugal exhaust fan for high-static restaurant duct systems."
    },
    {
      name: "Centrifugal Backward Fan",
      category: "exhaust",
      categoryLabel: "Exhaust System",
      image: "assets/images/05-Centrifugal-Backward-Curved-Blade-Fan.jpg",
      desc: "Backward-curved centrifugal blade fan delivering strong suction and low-maintenance operation."
    },
    {
      name: "Centrifugal Forward Fan",
      category: "exhaust",
      categoryLabel: "Exhaust System",
      image: "assets/images/06-Centrifugal-Forward-Curved-Blade-Fan.jpg",
      desc: "Forward-curved centrifugal blower unit for high-volume hospitality exhaust installations."
    },
    {
      name: "Stainless Steel Grease Trap",
      category: "exhaust",
      categoryLabel: "Exhaust & Drainage",
      image: "assets/images/29-Stainless-steel-steel-grease-trap.jpg",
      desc: "Food-grade stainless steel grease interceptor protecting commercial kitchen plumbing lines."
    },

    // Cooking Line & Shawarma / BBQ
    {
      name: "Stainless Steel Cooking Range",
      category: "cooking",
      categoryLabel: "Cooking Line",
      image: "assets/images/18-Stainless-steel-cooking-range.jpg",
      desc: "Heavy-duty commercial gas cooking range crafted in corrosion-resistant stainless steel."
    },
    {
      name: "Stainless Steel Cooking Range (5 Burner)",
      category: "cooking",
      categoryLabel: "Cooking Line",
      image: "assets/images/21-Stainless-steel-cooking-range-5-burners.jpg",
      desc: "Five-burner high-output commercial range built for busy hotel and restaurant lines."
    },
    {
      name: "Stainless Steel Cooking Range (Chinese Burner)",
      category: "cooking",
      categoryLabel: "Cooking Line",
      image: "assets/images/20-Stainless-steel-cooking-range-Chinese-burner.jpg",
      desc: "High-BTU wok and Chinese burner range with integrated splashback and water cooling deck."
    },
    {
      name: "Stainless Steel Bain Marie",
      category: "cooking",
      categoryLabel: "Cooking Line",
      image: "assets/images/19-Stainless-steel-Bain-Marie.jpg",
      desc: "Commercial hot food holding bain marie with gastronorm pan layout for catering and buffets."
    },
    {
      name: "Falafel Oven Steel Gas",
      category: "cooking",
      categoryLabel: "Cooking Line",
      image: "assets/images/07-Falafeel-Gas-Oven.jpg",
      desc: "Custom stainless steel gas falafel fryer and oven station built for rapid service."
    },
    {
      name: "Stainless Steel Shawarma Machine With Cabinet",
      category: "shawarma",
      categoryLabel: "Shawarma & BBQ",
      image: "assets/images/24-Stainless-steel-Shawarma-Machine-with-cabinet.jpg",
      desc: "Commercial vertical shawarma grill mounted on a hygienic stainless steel storage cabinet."
    },
    {
      name: "Stainless Steel Tandoor",
      category: "shawarma",
      categoryLabel: "Shawarma & BBQ",
      image: "assets/images/25-Stainless-steel-Tandoor.jpg",
      desc: "Insulated stainless steel commercial tandoor oven engineered for restaurants and catering."
    },
    {
      name: "Industrial Stainless Steel BBQ With Hood",
      category: "shawarma",
      categoryLabel: "Shawarma & BBQ",
      image: "assets/images/Product-2.png",
      desc: "Custom-fabricated charcoal and gas BBQ grill station paired with an integrated exhaust hood."
    },
    {
      name: "Stainless Steel Front Fatayer",
      category: "bakery",
      categoryLabel: "Bakery Equipment",
      image: "assets/images/Product-3.png",
      desc: "Front-service stainless steel fatayer oven and prep counter tailored for bakeries and cafes."
    },

    // Food Preparation & Neutral Line
    {
      name: "Stainless Steel Table",
      category: "neutral",
      categoryLabel: "Neutral Line",
      image: "assets/images/08-Stainless-Steel-Table.jpg",
      desc: "Reinforced commercial food preparation work table in brushed food-grade stainless steel."
    },
    {
      name: "Stainless Steel Table With Shelf",
      category: "neutral",
      categoryLabel: "Neutral Line",
      image: "assets/images/09-Stainless-Steel-Table-storage.jpg",
      desc: "Commercial prep table with undershelf storage for cookware, trays, and dry ingredients."
    },
    {
      name: "Stainless Steel Table With Shelf & Backsplash",
      category: "neutral",
      categoryLabel: "Neutral Line",
      image: "assets/images/Product-1.png",
      desc: "Wall-flush stainless steel prep table featuring an integrated hygienic backsplash and lower shelf."
    },
    {
      name: "Stainless Steel Table With Drawer",
      category: "neutral",
      categoryLabel: "Neutral Line",
      image: "assets/images/14-Stainless-Steel-Table-with-drawer.jpg",
      desc: "Heavy-duty kitchen work table equipped with smooth-slide stainless steel utility drawers."
    },

    // Sinks & Wash Units
    {
      name: "Stainless Steel Sink Single Bowl",
      category: "sinks",
      categoryLabel: "Sinks & Wash",
      image: "assets/images/15-Stainless-steel-sink-single-bowl.jpg",
      desc: "Deep single-bowl commercial stainless steel sink unit with backsplash and drainboard option."
    },
    {
      name: "Stainless Steel Sink Double Bowl",
      category: "sinks",
      categoryLabel: "Sinks & Wash",
      image: "assets/images/16-Stainless-steel-sink-two-bowl.jpg",
      desc: "Dual-compartment stainless steel washing and rinsing sink built for high-volume kitchens."
    },
    {
      name: "Stainless Steel Utensil Wash Sink",
      category: "sinks",
      categoryLabel: "Sinks & Wash",
      image: "assets/images/17-Stainless-steel-utensil-wash-sink.jpg",
      desc: "Extra-deep pot and utensil washing station fabricated for hotels, central kitchens, and catering."
    },

    // Cabinets & Storage
    {
      name: "Base Cabinet Without Door",
      category: "cabinets",
      categoryLabel: "Cabinets & Storage",
      image: "assets/images/10-Stainless-Steel-Base-Cabinet.jpg",
      desc: "Open-front stainless steel base storage cabinet for rapid kitchen access and organization."
    },
    {
      name: "Stainless Steel Base Cabinet",
      category: "cabinets",
      categoryLabel: "Cabinets & Storage",
      image: "assets/images/13-Stainless-Steel-Base-Cabinet.jpg",
      desc: "Enclosed stainless steel base cabinet with hinged or sliding doors for hygienic storage."
    },
    {
      name: "Stainless Steel Cabinet With Drawer",
      category: "cabinets",
      categoryLabel: "Cabinets & Storage",
      image: "assets/images/12-Stainless-steel-base-cabinet-with-drawer.jpg",
      desc: "Multi-purpose base cabinet combining enclosed shelving with top stainless steel drawers."
    },
    {
      name: "Stainless Steel Large Wall Cabinet",
      category: "cabinets",
      categoryLabel: "Cabinets & Storage",
      image: "assets/images/28-Stainless-steel-large-wall-cabinet.jpg",
      desc: "Wall-mounted overhead stainless steel storage cabinet maximizing vertical kitchen space."
    },
    {
      name: "Industrial Stainless Steel Wall Shelf",
      category: "cabinets",
      categoryLabel: "Cabinets & Storage",
      image: "assets/images/32-Industrial-Stainless-steel-wall-shelf.jpg",
      desc: "Heavy-load wall-mounted stainless steel shelf with reinforced brackets for commercial prep areas."
    },

    // Industrial Metal Fabrication
    {
      name: "Industrial Stainless Steel Hand Side Railings",
      category: "industrial",
      categoryLabel: "Industrial Fabrication",
      image: "assets/images/31-Industrial-Stainless-steel-hand-side-railings.jpg",
      desc: "Custom-welded stainless steel architectural hand and safety railings for commercial facilities."
    },
    {
      name: "Industrial MS Large Gate",
      category: "industrial",
      categoryLabel: "Industrial Fabrication",
      image: "assets/images/33-Industrial-MS-Large-gate.jpg",
      desc: "Heavy-duty mild steel industrial gate custom-engineered and fabricated in our Doha facility."
    }
  ];

  const grid = document.getElementById("products-grid");
  const countEl = document.getElementById("products-count");
  const searchInput = document.getElementById("product-search");
  const filterBtns = document.querySelectorAll("[data-filter]");

  if (!grid) return;

  let activeCategory = "all";
  let searchTerm = "";

  // Read optional ?category= param from URL
  const urlParams = new URLSearchParams(window.location.search);
  const initialCat = urlParams.get("category");
  if (initialCat && Array.from(filterBtns).some((b) => b.dataset.filter === initialCat)) {
    activeCategory = initialCat;
    filterBtns.forEach((b) => b.classList.toggle("is-active", b.dataset.filter === activeCategory));
  }

  function render() {
    const q = searchTerm.trim().toLowerCase();
    const filtered = PRODUCTS.filter((p) => {
      const catMatch = activeCategory === "all" || p.category === activeCategory;
      const textMatch =
        !q ||
        p.name.toLowerCase().includes(q) ||
        p.categoryLabel.toLowerCase().includes(q) ||
        p.desc.toLowerCase().includes(q);
      return catMatch && textMatch;
    });

    if (countEl) {
      countEl.textContent = `Showing ${filtered.length} of ${PRODUCTS.length} products`;
    }

    if (!filtered.length) {
      grid.innerHTML = `
        <div style="grid-column:1/-1;text-align:center;padding:56px 24px;background:#f3f6f9;border-radius:14px;border:1px solid #dbe3eb;">
          <h3 style="margin:0;color:#0F2A47;font-size:20px;">No matching equipment found</h3>
          <p style="margin:8px 0 20px;color:#4b5b6b;">We custom-fabricate stainless steel kitchen equipment to any specification.</p>
          <a href="contact-us.html" class="btn btn--teal">Request Custom Fabrication</a>
        </div>
      `;
      return;
    }

    grid.innerHTML = filtered
      .map(
        (p) => `
      <article class="product-card">
        <div class="product-card-img" data-lightbox-src="${p.image}" data-lightbox-caption="${p.name}">
          <img src="${p.image}" alt="${p.name}" loading="lazy">
        </div>
        <div class="product-card-body">
          <span class="product-tag">${p.categoryLabel}</span>
          <h3 class="product-title">${p.name}</h3>
          <p class="product-desc">${p.desc}</p>
          <div class="product-actions">
            <button type="button" class="btn btn--teal btn--sm btn--full" data-quote-product="${p.name.replace(/"/g, "&quot;")}">Get Quote</button>
            <a class="btn btn--outline btn--sm" href="https://wa.me/97477134533?text=${encodeURIComponent(
              "Hello Rahis Trading, I would like a quote for: " + p.name
            )}" target="_blank" rel="noopener">WhatsApp</a>
          </div>
        </div>
      </article>
    `
      )
      .join("");
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.filter;
      filterBtns.forEach((b) => b.classList.toggle("is-active", b === btn));
      render();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      searchTerm = e.target.value;
      render();
    });
  }

  render();
})();
