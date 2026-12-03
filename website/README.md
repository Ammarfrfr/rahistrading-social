# Rahis Trading — Multi-Page Corporate Website

Static, zero-build multi-page website for **Rahis Trading and Contracting Company** (`rahistrading.com`), migrated cleanly from WordPress/Elementor into a fast, self-contained Netlify-ready site built on the **B Clean Corporate** design system.

---

## Site Architecture

| Route | File | Purpose |
| --- | --- | --- |
| `/` | `index.html` | Homepage: Hero + Quick Quote form, 20+ years speciality strip, company overview, 3-category range cards, Commercial Exhaust Systems spotlight, 4-step workflow, verified Google Reviews (6 testimonials), partner logos, and Birkat Al Awamer Google Map. |
| `/about-us` | `about-us.html` | Founder story (Mr. Rahis Shaikh, est. 2005), 3-photo fabrication showcase, Company History, Vision & Mission, and full 9-category product range links. |
| `/our-products` | `our-products.html` | Complete 30-product catalog migrated from `rahistrading.com/our-products/` with category filter pills, live search, image lightbox, and Quick Quote modal / WhatsApp inquiry links. |
| `/projects` | `projects.html` | Turnkey installations & Doha workshop gallery (exhaust hoods, GI ducting, rooftop fans, TIG welding) plus the 9 original portfolio photos (`01.jpg`–`09.jpg`) with lightbox zoom. |
| `/contact-us` | `contact-us.html` | Direct contact cards (address, phone/WhatsApp, email, hours), Netlify-ready inquiry form, and embedded Google Map for Birkat Al Awamer, GWC Warehouse B3, A4. 37. |
| `/thank-you` | `thank-you.html` | Confirmation page shown after Netlify Form submissions. |
| `/404` | `404.html` | Custom not-found page with navigation back to Home and Products. |

---

## Directory Structure

```text
website/
├── index.html
├── about-us.html
├── our-products.html
├── projects.html
├── contact-us.html
├── thank-you.html
├── 404.html
├── netlify.toml
├── sitemap.xml
├── robots.txt
├── README.md
└── assets/
    ├── css/
    │   └── styles.css        # B Clean Corporate design tokens & responsive layout
    ├── js/
    │   ├── main.js           # Mobile nav drawer, sticky header, lightbox, quote modal
    │   └── products.js       # 30-product structured catalog, category filters & search
    └── images/               # All 77 original assets pulled from rahistrading.com
        └── workshop/         # 10 high-resolution Doha workshop & hood installation photos
```

---

## Design System (`B Clean Corporate`)

All visual tokens live in `assets/css/styles.css` under `:root`:

- **Font**: `Manrope` (weights `400`, `500`, `600`, `700`, `800`)
- **Primary Navy**: `#0F2A47` (footer deep navy `#0a1d33`)
- **Teal Accent / CTA**: `#0B7F8B` (light teal on dark `#6fd3dd`)
- **Body & Muted Text**: `#1c2a39`, `#33475b`, `#4b5b6b`
- **Surfaces**: `#ffffff`, `#f3f6f9`, hero gradient `#eef3f8 → #f7fafc`
- **Borders**: `#e3e9ef` (dividers), `#dbe3eb` (cards), `#b9c4cf` (inputs)
- **Container**: `max-width: 1200px`, horizontal padding `32px` (`20px` on mobile)

---

## Migrated Assets

All **77 media files** from `rahistrading.com/wp-content/uploads/` were downloaded locally into `assets/images/` so the site has **zero dependency on the old WordPress server**:

- **Brand & Icons**: `Rahis-trading-logo.svg`, `Rahis-trading-logo-white.png`, `Rahis-trading-favicon.jpg`, `20-Years-of-experience.svg`, `Hi-tech-manufacturing.svg`, `High-performance-products.svg`, `On-time-delivery.svg`
- **Products**: `01-Industrail-Kitchen-Hood.jpg` through `33-Industrial-MS-Large-gate.jpg`, `Product-1.png`, `Product-2.png`, `Product-3.png`
- **About & Vision/Mission**: `About-Us-scaled.webp`, `About-Us-1.webp`, `Abut-us-2.webp`, `About-Us-3.webp`, `vision.jpg`, `mission.jpg`
- **Portfolio Gallery**: `01.jpg` through `09.jpg`
- **Client Logos**: `bastil.png`, `bolier.png`, `darkside.png`, `digit.png`, `Edgewater.png`, `fifthflour.png`
- **Workshop / Exhaust Photos** (`assets/images/workshop/`): `hood.jpg`, `duct.jpg`, `fan-roof.jpg`, `install.jpg`, `welding.jpg`, `workshop.jpg`, etc.

---

## Deploying to Netlify

### Option 1 — Netlify Drop (Fastest, 10 seconds)
1. Go to [app.netlify.com/drop](https://app.netlify.com/drop).
2. Drag and drop the `website/` folder.
3. Done — forms (`quick-quote`, `product-quote`, `contact`) and pretty URLs (`/about-us/`, `/our-products/`, `/projects/`, `/contact-us/`) work automatically via `netlify.toml`.

### Option 2 — GitHub + Netlify Continuous Deploy
1. Connect this repository in Netlify.
2. Set **Base directory** to `website` and **Publish directory** to `website` (leave **Build command** empty).
3. In **Site configuration → Forms**, add email notification to `info@rahistrading.com` so all quote & contact submissions land directly in the inbox.

### Option 3 — Netlify CLI
```bash
cd website
npx netlify-cli deploy --prod --dir=.
```

---

## Local Preview

```bash
cd website
python3 -m http.server 8080
```
Open `http://localhost:8080`.
