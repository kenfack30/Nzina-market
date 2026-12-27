const API_BASE_URL = "http://127.0.0.1:8000";
const API = API_BASE_URL;
const TOKEN_KEY = "nzina_token";
const USER_KEY = "nzina_user";
const CART_KEY = "nzina_cart";

const app = {
  token: null,
  user: null,
  cart: [],
  currentType: "physical",
  currentCategory: null,
  searchQuery: "",
  sellType: "physical",
  adDuration: 1,
  pendingPhotos: [],        // {file, url} pour aperçu + upload
  pendingCover: null,       // {file, url} pour couverture numérique
  adTimerMs: 600000,        // 10 minutes
  adTimeoutId: null,
  adLastActivity: null,
  adModalShown: false,

  init() {
    this.token = localStorage.getItem(TOKEN_KEY);
    this.user = localStorage.getItem(USER_KEY) ? JSON.parse(localStorage.getItem(USER_KEY)) : null;
    const savedCart = localStorage.getItem(CART_KEY);
    this.cart = savedCart ? JSON.parse(savedCart) : [];

    if (!this.token || !this.user) {
      this.showAuthScreen();
    } else {
      this.showMainApp();
      this.loadProducts();
      this.initPWA();
    }

    this.bindAuthEvents();
    this.bindCartEvents();
  },

  /* ---------- Auth ---------- */
  showAuthScreen() {
    const tpl = document.getElementById("tpl-auth-screen").content.cloneNode(true);
    document.getElementById("app").innerHTML = "";
    document.getElementById("app").appendChild(tpl);
    this.bindAuthEvents();
  },

  showMainApp() {
    const tpl = document.getElementById("tpl-main-app").content.cloneNode(true);
    document.getElementById("app").innerHTML = "";
    document.getElementById("app").appendChild(tpl);
    this.bindCartEvents();
    this.loadCategories();
    this.loadProducts();
    this.loadFeedAds();
    this.updateCartBadge();
    this.setupPhotoPreviews();
    if (this.user) {
      document.getElementById("profile-name").textContent = this.user.full_name || "Utilisateur";
      document.getElementById("profile-role").textContent = this.user.role || "user";
      document.getElementById("profile-city").textContent = this.user.city || "—";
      document.getElementById("profile-balance").textContent = (this.user.balance || 0) + " FCFA";
      document.getElementById("profile-rating").textContent = (this.user.average_rating || 0).toFixed(1);
      document.getElementById("profile-sales").textContent = this.user.total_sales || 0;
      document.getElementById("profile-sub-status").textContent = this.user.is_verified_seller ? "Actif (Vendeur Vérifié)" : "Inactif";
      this.loadMyOrders();
      this.loadMyCampaigns();
    }
    this.startAdTimer();
  },

  /* ---------- Minuteur de publicité (10 min) ---------- */
  startAdTimer() {
    if (this.adTimeoutId) clearTimeout(this.adTimeoutId);
    this.adLastActivity = Date.now();
    this.adTimeoutId = setTimeout(() => this.showAdModal(), this.adTimerMs);
  },

  resetAdTimer() {
    if (this.adTimeoutId) clearTimeout(this.adTimeoutId);
    this.adLastActivity = Date.now();
    this.adTimeoutId = setTimeout(() => this.showAdModal(), this.adTimerMs);
  },

  async showAdModal() {
    if (this.adModalShown) return;
    this.adModalShown = true;

    // Déterminer la ville de l'utilisateur
    const city = (this.user && this.user.city) ? this.user.city : null;

    try {
      const res = await fetch(`${API}/api/v1/ads/campaigns/active?city=${encodeURIComponent(city || "")}`, {
        headers: this.token ? { Authorization: `Bearer ${this.token}` } : {}
      });
      const ads = await res.json() || [];
      const ad = ads.length > 0 ? ads[0] : null;
    } catch (e) {
      var ad = null;
    }

    // Créer le modal de publicité
    const modal = document.createElement("div");
    modal.style.position = "fixed";
    modal.style.top = 0; modal.style.left = 0; modal.style.right = 0; modal.style.bottom = 0;
    modal.style.background = "rgba(0,0,0,0.7)";
    modal.style.zIndex = "9999";
    modal.style.display = "flex";
    modal.style.alignItems = "center";
    modal.style.justifyContent = "center";
    modal.id = "ad-session-modal";

    if (ad) {
      modal.innerHTML = `
        <div style="background:#fff;border-radius:1rem;padding:1.5rem;max-width:400px;width:90%;max-height:80vh;overflow-y:auto;box-shadow:0 20px 40px rgba(0,0,0,0.2);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem;">
            <span style="background:var(--emerald);color:#fff;font-size:0.65rem;font-weight:800;padding:2px 7px;border-radius:4px;">Sponsorisé</span>
            <button onclick="app.closeAdModal()" style="background:none;border:none;font-size:1.5rem;color:#9ca3af;">✕</button>
          </div>
          <div style="font-weight:800;font-size:1rem;margin-bottom:0.5rem;">${this.escapeHtml(ad.title)}</div>
          <div style="font-size:0.85rem;color:#4b5563;margin-bottom:1rem;">${this.escapeHtml(ad.description)}</div>
          <div style="font-size:0.75rem;color:#6b7280;margin-bottom:1rem;">${ad.target_city ? "Ciblé: " + ad.target_city : "Tout le Cameroun"}</div>
          <button onclick="app.clickSessionAd(${ad.id})" style="width:100%;padding:0.75rem;background:var(--indigo);color:#fff;border-radius:0.8rem;font-weight:700;">Voir la publicité</button>
          <button onclick="app.closeAdModal()" style="width:100%;padding:0.6rem;margin-top:0.5rem;background:#f3f4f6;color:#374151;border-radius:0.8rem;font-weight:600;">Continuer</button>
        </div>`;
    } else {
      modal.innerHTML = `
        <div style="background:#fff;border-radius:1rem;padding:1.5rem;max-width:400px;width:90%;max-height:80vh;overflow-y:auto;box-shadow:0 20px 40px rgba(0,0,0,0.2);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem;">
            <span style="background:#9ca3af;color:#fff;font-size:0.65rem;font-weight:800;padding:2px 7px;border-radius:4px;">Publicité externe</span>
            <button onclick="app.closeAdModal()" style="background:none;border:none;font-size:1.5rem;color:#9ca3af;">✕</button>
          </div>
          <div style="font-weight:800;font-size:1rem;margin-bottom:0.5rem;">Publicité externe (AdMob)</div>
          <div style="font-size:0.85rem;color:#4b5563;margin-bottom:1rem;">Emplacement réservé pour annonce externe.</div>
          <button onclick="app.closeAdModal()" style="width:100%;padding:0.75rem;background:var(--indigo);color:#fff;border-radius:0.8rem;font-weight:700;">Fermer</button>
        </div>`;
    }

    document.body.appendChild(modal);
  },

  async clickSessionAd(adId) {
    try {
      await fetch(`${API}/api/v1/ads/campaigns/${adId}/click`, {
        method: "POST",
        headers: { Authorization: `Bearer ${this.token}` }
      });
    } catch (e) {}
    this.closeAdModal();
  },

  closeAdModal() {
    const modal = document.getElementById("ad-session-modal");
    if (modal) modal.remove();
    this.adModalShown = false;
    this.resetAdTimer();
  },

  getTimeUntilNextAd() {
    if (!this.adLastActivity) return 0;
    const elapsed = Date.now() - this.adLastActivity;
    const remaining = Math.max(0, this.adTimerMs - elapsed);
    return Math.ceil(remaining / 60000); // en minutes
  },

  /* ---------- Auth ---------- */

  bindAuthEvents() {
    const authForm = document.getElementById("auth-form");
    const loginForm = document.getElementById("login-form");
    const switchLogin = document.getElementById("switch-to-login");
    const switchRegister = document.getElementById("switch-to-register");

    if (switchLogin) {
      switchLogin.onclick = (e) => {
        e.preventDefault();
        document.getElementById("auth-form").classList.add("hidden");
        document.getElementById("login-form").classList.remove("hidden");
      };
    }
    if (switchRegister) {
      switchRegister.onclick = (e) => {
        e.preventDefault();
        document.getElementById("login-form").classList.add("hidden");
        document.getElementById("auth-form").classList.remove("hidden");
      };
    }

    if (authForm) {
      authForm.onsubmit = async (e) => {
        e.preventDefault();
        const btn = document.getElementById("auth-submit-btn");
        const orig = btn.textContent;
        btn.textContent = "Inscription en cours…";
        btn.disabled = true;

        try {
          const res = await fetch(`${API}/api/v1/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              full_name: document.getElementById("reg-name").value,
              email: document.getElementById("reg-email").value,
              phone: document.getElementById("reg-phone").value,
              city: document.getElementById("reg-city").value,
              password: document.getElementById("reg-password").value
            })
          });
          if (!res.ok) throw new Error(await res.text());
          const data = await res.json();
          localStorage.setItem(TOKEN_KEY, data.access_token);
          localStorage.setItem(USER_KEY, JSON.stringify({ id: data.user_id }));
          this.token = data.access_token;
          this.user = { id: data.user_id };
          this.showMainApp();
        } catch (err) {
          this.toast("Erreur : " + err.message);
        } finally {
          btn.textContent = orig;
          btn.disabled = false;
        }
      };
    }

    if (loginForm) {
      loginForm.onsubmit = async (e) => {
        e.preventDefault();
        const btn = document.getElementById("login-submit-btn");
        const orig = btn.textContent;
        btn.textContent = "Connexion…";
        btn.disabled = true;

        try {
          const res = await fetch(`${API}/api/v1/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              email: document.getElementById("login-email").value,
              password: document.getElementById("login-password").value
            })
          });
          if (!res.ok) throw new Error("Identifiants invalides");
          const data = await res.json();
          localStorage.setItem(TOKEN_KEY, data.access_token);
          localStorage.setItem(USER_KEY, JSON.stringify(data.user || { id: data.user_id }));
          this.token = data.access_token;
          this.user = data.user || { id: data.user_id };
          this.showMainApp();
        } catch (err) {
          this.toast(err.message);
        } finally {
          btn.textContent = orig;
          btn.disabled = false;
        }
      };
    }
  },

  /* ---------- Navigation ---------- */
  showTab(tab) {
    document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(el => el.classList.add("hidden"));
    const el = document.getElementById("tab-" + tab);
    if (el) {
      el.classList.remove("hidden");
      el.classList.add("active");
    }
    document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
    const navEl = document.getElementById("nav-" + tab);
    if (navEl) navEl.classList.add("active");

    if (tab === "home") {
      this.loadProducts();
      this.loadFeedAds();
    } else if (tab === "profile") {
      this.loadMyOrders();
      this.loadMyCampaigns();
      this.refreshProfileUI();
    } else if (tab === "ads") {
      this.loadMyCampaigns();
    }
  },

  goHome() { this.showTab("home"); },

  setType(type) {
    this.currentType = type;
    document.getElementById("tab-physical").classList.toggle("active", type === "physical");
    document.getElementById("tab-digital").classList.toggle("active", type === "digital");
    document.getElementById("tab-physical").classList.toggle("digital", type === "digital");
    document.getElementById("tab-digital").classList.toggle("digital", type === "digital");
    this.loadCategories();
    this.loadProducts();
  },

  /* ---------- Catégories ---------- */
  async loadCategories() {
    // Remplit le select de catégories selon le type de vente
    const select = document.getElementById("sell-category");
    if (!select) return;
    try {
      const res = await fetch(`${API}/api/v1/products/categories?type=${this.sellType}`, {
        headers: this.token ? { Authorization: `Bearer ${this.token}` } : {}
      });
      const cats = await res.json() || [];
      select.innerHTML = '<option value="">Choisir une catégorie</option>' +
        cats.map(c => `<option value="${c.id}">${this.escapeHtml(c.name)}</option>`).join("");
    } catch (e) {
      select.innerHTML = '<option value="">Erreur chargement catégories</option>';
    }

    // Puces de catégories pour le filtre d'accueil
    const container = document.getElementById("category-pills");
    if (!container) return;
    const cats = this.currentType === "physical"
      ? ["Toutes", "Électronique", "Mode", "Maison", "Alimentation", "Autres"]
      : ["Toutes", "E-books", "Formations", "Templates", "Logiciels"];
    container.innerHTML = cats.map(c => `
      <button class="category-pill ${c === "Toutes" ? "active" : ""}" onclick="app.setCategory('${c === "Toutes" ? null : c}')">${this.escapeHtml(c)}</button>
    `).join("");
  },

  setCategory(cat) {
    this.currentCategory = cat;
    document.querySelectorAll(".category-pill").forEach(el => {
      el.classList.toggle("active", el.textContent === (cat || "Toutes"));
    });
    this.loadProducts();
  },

  async searchProducts() {
    const city = document.getElementById("search-city").value;
    const min = document.getElementById("search-min-price").value;
    const max = document.getElementById("search-max-price").value;
    this.showTab("home");
    this._searchFilters = { city, min_price: min || null, max_price: max || null };
    this.loadProducts();
  },

  /* ---------- Photos / prévisualisation ---------- */
  setupPhotoPreviews() {
    const photoInput = document.getElementById("sell-photos");
    if (photoInput) {
      photoInput.onchange = (e) => {
        const files = Array.from(e.target.files || []).slice(0, 5);
        const preview = document.getElementById("photo-preview");
        preview.innerHTML = "";
        this.pendingPhotos = [];
        files.forEach(file => {
          if (!file.type.startsWith("image/")) return;
          const url = URL.createObjectURL(file);
          this.pendingPhotos.push({ file, url });
          preview.innerHTML += `
            <div class="photo-thumb" style="position:relative;">
              <img src="${url}" style="width:80px;height:80px;object-fit:cover;border-radius:0.6rem;border:1px solid var(--gray-200);">
              <button type="button" onclick="app.removePhoto(${this.pendingPhotos.length - 1})" style="position:absolute;top:-6px;right:-6px;background:#ef4444;color:#fff;border-radius:50%;width:20px;height:20px;font-size:0.7rem;display:flex;align-items:center;justify-content:center;">✕</button>
            </div>`;
        });
      };
    }

    const coverInput = document.getElementById("sell-digital-cover");
    if (coverInput) {
      coverInput.onchange = (e) => {
        const file = e.target.files?.[0];
        if (!file) { this.pendingCover = null; document.getElementById("digital-cover-preview").innerHTML = ""; return; }
        const url = URL.createObjectURL(file);
        this.pendingCover = { file, url };
        document.getElementById("digital-cover-preview").innerHTML = `
          <div class="photo-thumb" style="position:relative;">
            <img src="${url}" style="width:80px;height:80px;object-fit:cover;border-radius:0.6rem;border:1px solid var(--gray-200);">
            <button type="button" onclick="app.removeCover()" style="position:absolute;top:-6px;right:-6px;background:#ef4444;color:#fff;border-radius:50%;width:20px;height:20px;font-size:0.7rem;display:flex;align-items:center;justify-content:center;">✕</button>
          </div>`;
      };
    }
  },

  removePhoto(idx) {
    this.pendingPhotos.splice(idx, 1);
    const preview = document.getElementById("photo-preview");
    preview.innerHTML = "";
    this.pendingPhotos.forEach((p, i) => {
      preview.innerHTML += `
        <div class="photo-thumb" style="position:relative;">
          <img src="${p.url}" style="width:80px;height:80px;object-fit:cover;border-radius:0.6rem;border:1px solid var(--gray-200);">
          <button type="button" onclick="app.removePhoto(${i})" style="position:absolute;top:-6px;right:-6px;background:#ef4444;color:#fff;border-radius:50%;width:20px;height:20px;font-size:0.7rem;display:flex;align-items:center;justify-content:center;">✕</button>
        </div>`;
    });
    document.getElementById("sell-photos").value = "";
  },

  removeCover() {
    this.pendingCover = null;
    document.getElementById("digital-cover-preview").innerHTML = "";
    document.getElementById("sell-digital-cover").value = "";
  },

  async uploadFile(file) {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${API}/api/v1/products/upload`, {
      method: "POST",
      headers: { Authorization: `Bearer ${this.token}` },
      body: formData
    });
    if (!res.ok) throw new Error("Échec upload image");
    const data = await res.json();
    return data.url;
  },

  /* ---------- Produits ---------- */
  async loadProducts() {
    const grid = document.getElementById("product-grid");
    const empty = document.getElementById("empty-state");
    if (!grid) return;
    grid.innerHTML = '<div class="col-span-full text-center py-8 text-gray-500">Chargement…</div>';
    empty.classList.add("hidden");

    try {
      const endpoint = this.currentType === "physical" ? "/api/v1/products/physical" : "/api/v1/products/digital";
      const params = new URLSearchParams();
      if (this.currentCategory) params.append("category", this.currentCategory);
      if (this._searchFilters) {
        if (this._searchFilters.city) params.append("city", this._searchFilters.city);
        if (this._searchFilters.min_price) params.append("min_price", this._searchFilters.min_price);
        if (this._searchFilters.max_price) params.append("max_price", this._searchFilters.max_price);
      }
      const res = await fetch(`${API}${endpoint}?${params}`, {
        headers: this.token ? { Authorization: `Bearer ${this.token}` } : {}
      });
      if (!res.ok) throw new Error("Échec de chargement");
      const products = await res.json() || [];

      grid.innerHTML = "";
      if (products.length === 0) {
        empty.classList.remove("hidden");
      } else {
        grid.innerHTML = products.map(p => {
          const firstPhoto = p.photos ? (Array.isArray(p.photos) ? p.photos[0] : (typeof p.photos === "string" && p.photos.startsWith("[") ? JSON.parse(p.photos)[0] : p.photos)) : null;
          const cover = p.cover_image || firstPhoto;
          const imgSrc = cover || 'https://via.placeholder.com/300x130?text=Produit';
          return `
            <div class="product-card" onclick="app.openProduct(${p.id})">
              <div class="product-image">
                <img src="${imgSrc}" alt="${this.escapeHtml(p.title)}">
                ${p.is_verified_seller ? '<span class="verified-badge">Vendeur Vérifié</span>' : ''}
                <span class="product-badge ${this.currentType==='digital'?'digital':''}">${this.currentType === 'digital' ? 'Numérique' : 'Physique'}</span>
              </div>
              <div class="product-info">
                <div class="product-title">${this.escapeHtml(p.title)}</div>
                <div class="product-price ${this.currentType==='digital'?'digital':''}">${p.price} FCFA</div>
                <div class="product-meta">${this.escapeHtml(p.seller_name || 'Vendeur')} • ${p.shipping_city || p.city || ''}</div>
                <div style="margin-top:auto; display:flex; gap:0.25rem;">
                  <span class="star ${Math.floor((p.seller_rating||0))>=1?'filled':''}">★</span>
                  <span class="star ${Math.floor((p.seller_rating||0))>=2?'filled':''}">★</span>
                  <span class="star ${Math.floor((p.seller_rating||0))>=3?'filled':''}">★</span>
                  <span class="star ${Math.floor((p.seller_rating||0))>=4?'filled':''}">★</span>
                  <span class="star ${Math.floor((p.seller_rating||0))>=5?'filled':''}">★</span>
                </div>
                <button class="add-to-cart" onclick="event.stopPropagation(); app.addToCart(${JSON.stringify(p).replace(/"/g, '&quot;')})">Ajouter</button>
              </div>
            </div>`;
        }).join("");
      }
    } catch (err) {
      grid.innerHTML = '<div class="col-span-full text-center py-8 text-red-500">Erreur de chargement</div>';
      this.toast(err.message);
    }
  },

  escapeHtml(text) {
    if (!text) return "";
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  },

  openProduct(id) {
    this.toast("Produit #" + id);
  },

  setSellType(type) {
    this.sellType = type;
    document.getElementById("sell-tab-physical").classList.toggle("active", type === "physical");
    document.getElementById("sell-tab-digital").classList.toggle("active", type === "digital");
    document.getElementById("sell-fields-physical").classList.toggle("hidden", type !== "physical");
    document.getElementById("sell-fields-digital").classList.toggle("hidden", type !== "digital");
    this.loadCategories();
  },

  async publishProduct(e) {
    e.preventDefault();
    const btn = document.getElementById("sell-submit-btn");
    const orig = btn.textContent;
    btn.textContent = "Publication…";
    btn.disabled = true;

    const category = document.getElementById("sell-category").value;
    const title = document.getElementById("sell-title").value;
    const desc = document.getElementById("sell-desc").value;
    const price = parseInt(document.getElementById("sell-price").value);
    const endpoint = this.sellType === "physical" ? "/api/v1/products/physical" : "/api/v1/products/digital";

    try {
      // 1. Uploader les photos physiques
      let photoUrls = [];
      if (this.sellType === "physical" && this.pendingPhotos.length > 0) {
        for (const p of this.pendingPhotos) {
          const url = await this.uploadFile(p.file);
          photoUrls.push(url);
        }
      }

      // 2. Uploader la couverture numérique
      let coverUrl = null;
      if (this.sellType === "digital" && this.pendingCover) {
        coverUrl = await this.uploadFile(this.pendingCover.file);
      }

      const body = {
        category_id: parseInt(category),
        title,
        description: desc,
        price,
        photos: photoUrls,
        cover_image: coverUrl
      };

      if (this.sellType === "physical") {
        body.stock = parseInt(document.getElementById("sell-stock").value) || 1;
        body.shipping_city = document.getElementById("sell-city").value;
      } else {
        body.file_size = parseInt(document.getElementById("sell-file-size").value) || 0;
        body.file_path = coverUrl; // pour le numérique, on stocke l'URL de la couverture comme fichier
      }

      const res = await fetch(`${API}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.token}` },
        body: JSON.stringify(body)
      });
      if (!res.ok) throw new Error(await res.text());
      await res.json();
      this.toast("Produit publié avec succès !");
      document.getElementById("sell-form").reset();
      this.pendingPhotos = [];
      this.pendingCover = null;
      document.getElementById("photo-preview").innerHTML = "";
      document.getElementById("digital-cover-preview").innerHTML = "";
      this.showTab("home");
      this.loadProducts();
    } catch (err) {
      this.toast("Erreur : " + err.message);
    } finally {
      btn.textContent = orig;
      btn.disabled = false;
    }
  },

  /* ---------- Panier ---------- */
  bindCartEvents() {
    const cartBtn = document.getElementById("cart-btn");
    const closeCart = document.getElementById("close-cart");
    const checkoutBtn = document.getElementById("checkout-btn");
    if (cartBtn) cartBtn.onclick = () => this.toggleCart();
    if (closeCart) closeCart.onclick = () => this.toggleCart();
    if (checkoutBtn) checkoutBtn.onclick = () => this.checkout();
    this.updateCartBadge();
  },

  toggleCart() {
    const sidebar = document.getElementById("cart-sidebar");
    const overlay = document.getElementById("cart-overlay");
    if (!sidebar) return;
    const open = !sidebar.classList.contains("open");
    if (open) {
      sidebar.classList.add("open");
      overlay.style.display = "block";
      this.renderCart();
    } else {
      sidebar.classList.remove("open");
      overlay.style.display = "none";
    }
  },

  addToCart(product) {
    this.cart.push(product);
    localStorage.setItem(CART_KEY, JSON.stringify(this.cart));
    this.updateCartBadge();
    this.toast("Ajouté au panier");
  },

  updateCartBadge() {
    const badge = document.getElementById("cart-badge");
    const countEl = document.getElementById("cart-count");
    if (!badge) return;
    if (this.cart.length > 0) {
      badge.textContent = this.cart.length;
      badge.classList.remove("hidden");
      if (countEl) countEl.textContent = this.cart.length;
    } else {
      badge.classList.add("hidden");
      if (countEl) countEl.textContent = "0";
    }
  },

  renderCart() {
    const container = document.getElementById("cart-items");
    const totalEl = document.getElementById("cart-total");
    if (!container) return;
    if (this.cart.length === 0) {
      container.innerHTML = '<p class="text-gray-500 text-center py-4">Panier vide</p>';
      totalEl.textContent = "0 FCFA";
      return;
    }
    container.innerHTML = this.cart.map((item, i) => {
      const firstPhoto = item.photos ? (Array.isArray(item.photos) ? item.photos[0] : (typeof item.photos === "string" && item.photos.startsWith("[") ? JSON.parse(item.photos)[0] : item.photos)) : null;
      const imgSrc = firstPhoto || 'https://via.placeholder.com/60x60';
      return `
        <div class="cart-item">
          <img src="${imgSrc}" alt="${this.escapeHtml(item.title)}">
          <div class="cart-item-info">
            <div class="cart-item-title">${this.escapeHtml(item.title)}</div>
            <div class="cart-item-price">${item.price} FCFA</div>
          </div>
        </div>`;
    }).join("");
    const total = this.cart.reduce((sum, i) => sum + (i.price || 0), 0);
    totalEl.textContent = total + " FCFA";
  },

  async checkout() {
    if (this.cart.length === 0) {
      this.toast("Panier vide");
      return;
    }
    const total = this.cart.reduce((sum, i) => sum + (i.price || 0), 0);
    const seller_id = this.cart[0].seller_id || 1;

    try {
      const res = await fetch(`${API}/api/v1/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.token}` },
        body: JSON.stringify({
          seller_id,
          total_amount: total,
          payment_method: "notchpay",
          address: "Adresse de livraison",
          phone: this.user.phone || ""
        })
      });
      if (!res.ok) throw new Error("Échec création commande");
      const data = await res.json();

      const payRes = await fetch(`${API}/api/v1/payments/initiate`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.token}` },
        body: JSON.stringify({
          order_id: data.order_number,
          amount: total,
          email: this.user.email || "",
          description: "Paiement commande " + data.order_number
        })
      });
      if (!payRes.ok) throw new Error("Échec initiation paiement");

      const simRes = await fetch(`${API}/api/v1/payments/simulate?order_id=${data.order_number}`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${this.token}` }
      });
      if (!simRes.ok) throw new Error("Échec simulation paiement");

      this.cart = [];
      localStorage.setItem(CART_KEY, JSON.stringify([]));
      this.updateCartBadge();
      this.toggleCart();
      this.toast("Commande payée : " + data.order_number);
      this.loadProducts();
      this.refreshProfileUI();
    } catch (err) {
      this.toast(err.message);
    }
  },

  /* ---------- Profil ---------- */
  refreshProfileUI() {
    if (!this.user) return;
    document.getElementById("profile-name").textContent = this.user.full_name || "Utilisateur";
    document.getElementById("profile-role").textContent = this.user.role || "user";
    document.getElementById("profile-city").textContent = this.user.city || "—";
    document.getElementById("profile-balance").textContent = (this.user.balance || 0) + " FCFA";
    document.getElementById("profile-rating").textContent = (this.user.average_rating || 0).toFixed(1);
    document.getElementById("profile-sales").textContent = this.user.total_sales || 0;
    document.getElementById("profile-sub-status").textContent = this.user.is_verified_seller ? "Actif (Vendeur Vérifié)" : "Inactif";
  },

  async loadMyOrders() {
    try {
      const res = await fetch(`${API}/api/v1/users/orders`, {
        headers: { Authorization: `Bearer ${this.token}` }
      });
      if (!res.ok) throw new Error("Impossible de charger les commandes");
      const orders = await res.json() || [];
      const el = document.getElementById("orders-list");
      if (!el) return;
      if (orders.length === 0) {
        el.innerHTML = "Aucune commande pour le moment.";
      } else {
        el.innerHTML = orders.map(o => `
          <div style="margin-bottom:0.6rem; padding:0.5rem; background:#f9fafb; border-radius:0.6rem;">
            <div style="font-weight:700; font-size:0.85rem;">${o.order_number} — ${o.total_amount} FCFA</div>
            <div style="font-size:0.78rem; color:var(--gray-600);">Statut: ${o.status} • ${o.payment_status}</div>
          </div>
        `).join("");
      }
    } catch (err) {
      this.toast(err.message);
    }
  },

  showSubscribe() {
    if (this.user.is_verified_seller) {
      this.toast("Vous êtes déjà Vendeur Vérifié");
      return;
    }
    if (confirm("Activer l'abonnement Vendeur Vérifié (5 000 FCFA/mois) ?")) {
      this.subscribe();
    }
  },

  async subscribe() {
    try {
      const res = await fetch(`${API}/api/v1/users/subscribe`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.token}` },
        body: JSON.stringify({ duration_months: 1 })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      this.toast("Abonnement activé ! Vous êtes Vendeur Vérifié.");
      this.user.is_verified_seller = 1;
      this.refreshProfileUI();
      this.loadProducts();
    } catch (err) {
      this.toast("Erreur : " + err.message);
    }
  },

  /* ---------- Nzina Ads ---------- */
  async loadFeedAds() {
    const container = document.getElementById("feed-ads");
    if (!container) return;
    try {
      const res = await fetch(`${API}/api/v1/feed/?city=${encodeURIComponent(this.user.city || "")}`);
      if (!res.ok) throw new Error("Erreur feed");
      const data = await res.json();
      container.innerHTML = "";
      if (data.ads && data.ads.length > 0) {
        container.classList.remove("hidden");
        container.innerHTML = data.ads.map(ad => `
          <div class="ad-card" onclick="app.trackAd(${ad.id})">
            <div class="ad-tag">Sponsorisé</div>
            <div class="ad-title">${this.escapeHtml(ad.title)}</div>
            <div class="ad-desc">${this.escapeHtml(ad.description)}</div>
            <div class="ad-meta">${ad.target_city ? "Ciblé: " + ad.target_city : "Tout le Cameroun"}</div>
          </div>
        `).join("");
      } else if (data.external_ad_slots && data.external_ad_slots.length > 0) {
        container.classList.remove("hidden");
        container.innerHTML = `<div class="ad-slot">Publicité externe (AdMob) — emplacement réservé</div>`;
      } else {
        container.classList.add("hidden");
      }
    } catch (err) {
      // silencieux
    }
  },

  async trackAd(adId) {
    try {
      await fetch(`${API}/api/v1/ads/campaigns/${adId}/click`, {
        method: "POST",
        headers: { Authorization: `Bearer ${this.token}` }
      });
    } catch (e) {}
    this.toast("Publicité cliquée");
  },

  async loadMyCampaigns() {
    const el = document.getElementById("my-campaigns");
    if (!el) return;
    try {
      const res = await fetch(`${API}/api/v1/ads/campaigns`, {
        headers: { Authorization: `Bearer ${this.token}` }
      });
      if (!res.ok) throw new Error("Impossible de charger les campagnes");
      const campaigns = await res.json() || [];
      if (campaigns.length === 0) {
        el.innerHTML = "Aucune campagne pour le moment.";
      } else {
        el.innerHTML = campaigns.map(c => `
          <div style="margin-bottom:0.6rem; padding:0.5rem; background:#f9fafb; border-radius:0.6rem;">
            <div style="font-weight:700; font-size:0.85rem;">${this.escapeHtml(c.title)}</div>
            <div style="font-size:0.78rem; color:var(--gray-600);">${c.price_paid} FCFA • ${c.duration_days}j • ${c.target_city || "Tout le Cameroun"} • Impressions: ${c.impressions} • Clics: ${c.clicks}</div>
          </div>
        `).join("");
      }
    } catch (err) {
      el.innerHTML = "Erreur de chargement.";
    }
  },

  async createAdCampaign(e) {
    e.preventDefault();
    const btn = document.getElementById("ad-submit-btn");
    const orig = btn.textContent;
    btn.textContent = "Création…";
    btn.disabled = true;

    const body = {
      title: document.getElementById("ad-title").value,
      description: document.getElementById("ad-desc").value,
      target_city: document.getElementById("ad-city").value || null,
      duration_days: parseInt(document.getElementById("ad-duration").value)
    };

    try {
      const res = await fetch(`${API}/api/v1/ads/campaigns`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${this.token}` },
        body: JSON.stringify(body)
      });
      if (!res.ok) throw new Error(await res.text());
      await res.json();
      this.toast("Campagne créée !");
      document.getElementById("ads-form").reset();
      this.loadMyCampaigns();
      this.showTab("profile");
    } catch (err) {
      this.toast("Erreur : " + err.message);
    } finally {
      btn.textContent = orig;
      btn.disabled = false;
    }
  },

  /* ---------- Divers ---------- */
  logout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    localStorage.removeItem(CART_KEY);
    this.token = null;
    this.user = null;
    this.cart = [];
    this.showAuthScreen();
  },

  toast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.style.display = "block";
    setTimeout(() => { el.style.display = "none"; }, 3000);
  },

  initPWA() {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/static/sw.js").catch(() => {});
    }
  }
};

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => app.init());
} else {
  app.init();
}
