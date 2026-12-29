const instagramUrl = "https://www.instagram.com/ms_botique_official/";
const currency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});
const productGrid = document.querySelector("#product-grid");
const productFilters = document.querySelector("#product-filters");
const productSearch = document.querySelector("#product-search");
const catalogStatus = document.querySelector("#catalog-status");
const productEmpty = document.querySelector("#product-empty");
const journalGrid = document.querySelector("#journal-grid");
const journalStatus = document.querySelector("#journal-status");
const sampleNotice = document.querySelector("#sample-notice");
const bagPanel = document.querySelector("#bag-panel");
const bagBackdrop = document.querySelector("#bag-backdrop");
const bagOpenButton = document.querySelector("#bag-open");
const bagCount = document.querySelector("#bag-count");
const bagItems = document.querySelector("#bag-items");
const bagEmpty = document.querySelector("#bag-empty");
const bagStatus = document.querySelector("#bag-status");
const bagOrderLink = document.querySelector("#bag-order-link");
const footerContact = document.querySelector("#footer-contact");
const bagStorageKey = "ms-botique-bag";
let products = [];
let currentFilter = "All";
let bag = readBag();
let returnFocusTarget = null;

function readBag() {
  try {
    const savedBag = JSON.parse(localStorage.getItem(bagStorageKey) || "[]");
    if (!Array.isArray(savedBag)) return [];
    return savedBag.filter(entry =>
      entry && typeof entry.id === "string" &&
      Number.isInteger(entry.quantity) && entry.quantity > 0
    );
  } catch (error) {
    console.warn("The saved MS_Botique bag could not be read.", error);
    return [];
  }
}

function saveBag() {
  try {
    localStorage.setItem(bagStorageKey, JSON.stringify(bag));
    bagStatus.textContent = "";
  } catch (error) {
    console.error("The MS_Botique bag could not be saved in this browser.", error);
    bagStatus.textContent = "Your browser couldn't save the bag between visits.";
  }
}

function element(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function makeInstagramLink(label, className = "") {
  const link = element("a", className, label);
  link.href = instagramUrl;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function setCatalogStatus(message) {
  catalogStatus.replaceChildren(document.createTextNode(message));
}

function renderStoreSettings(settings) {
  if (!settings || typeof settings !== "object") return;
  document.querySelector("#hero-title-main").textContent = settings.heroTitle || "";
  document.querySelector("#hero-title-accent").textContent = settings.heroAccent || "";
  document.querySelector("#hero-description").textContent = settings.heroDescription || "";

  footerContact.replaceChildren();
  const phone = settings.contactPhone || "";
  const whatsapp = settings.contactWhatsApp || "";
  const email = settings.contactEmail || "";
  const location = settings.contactLocation || "";

  if (phone) {
    const link = element("a", "", `Call ${phone}`);
    link.href = `tel:${phone.replace(/[^\d+]/g, "")}`;
    footerContact.append(link);
  }
  if (whatsapp) {
    const link = element("a", "", `WhatsApp ${whatsapp}`);
    link.href = `https://wa.me/${whatsapp.replace(/\D/g, "")}`;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    footerContact.append(link);
  }
  if (email) {
    const link = element("a", "", email);
    link.href = `mailto:${email}`;
    footerContact.append(link);
  }
  if (location) footerContact.append(element("span", "", location));
  footerContact.hidden = footerContact.childElementCount === 0;
}

function renderFilters() {
  const categories = [...new Set(products.map(product => product.category))]
    .filter(category => category && category !== "The journal")
    .sort((left, right) => left.localeCompare(right));
  const filters = ["All", ...categories];
  if (!filters.includes(currentFilter)) currentFilter = "All";
  productFilters.replaceChildren();

  filters.forEach(filter => {
    const button = element("button", "filter-button", filter);
    button.type = "button";
    button.setAttribute("aria-pressed", String(currentFilter === filter));
    button.addEventListener("click", () => {
      currentFilter = filter;
      renderFilters();
      renderProducts();
    });
    productFilters.append(button);
  });
}

function renderProducts() {
  const query = productSearch.value.trim().toLocaleLowerCase();
  const visibleProducts = products.filter(product => {
    const matchesFilter = currentFilter === "All" || product.category === currentFilter;
    const searchText = `${product.title} ${product.description} ${product.category}`.toLocaleLowerCase();
    return matchesFilter && searchText.includes(query);
  });

  productGrid.replaceChildren();
  productEmpty.hidden = visibleProducts.length > 0;
  visibleProducts.forEach(product => productGrid.append(makeProductCard(product)));
}

function makeProductCard(product) {
  const card = element("article", "product-card");
  const imageWrap = element("div", "product-image-wrap");
  const image = element("img", "product-image");
  if (product.imageUrl) image.src = product.imageUrl;
  else image.classList.add("image-unavailable");
  image.alt = product.title;
  image.loading = "lazy";
  image.decoding = "async";
  image.addEventListener("error", () => {
    image.removeAttribute("src");
    image.alt = `${product.title} photo is unavailable`;
    image.classList.add("image-unavailable");
  }, { once: true });
  imageWrap.append(image);

  if (product.isFeatured || product.isSample) {
    imageWrap.append(element("span", "product-label", product.isSample ? "Preview piece" : "A little favourite"));
  }

  const info = element("div", "product-info");
  const copy = document.createElement("div");
  copy.append(element("h3", "", product.title));
  copy.append(element("p", "product-category", product.category));
  info.append(copy);
  const price = element("p", "product-price", currency.format(product.priceInr));
  if (product.originalPriceInr) {
    price.append(element("del", "", currency.format(product.originalPriceInr)));
  }
  info.append(price);

  const description = element("p", "product-description", product.description);
  const addButton = element("button", "add-to-bag");
  addButton.type = "button";
  addButton.append(document.createTextNode("＋ Add to your bag"));
  addButton.setAttribute("aria-label", `Add ${product.title} to your bag`);
  addButton.addEventListener("click", () => addToBag(product.id));

  card.append(imageWrap, info, description, addButton);
  return card;
}

function renderJournal(posts) {
  journalGrid.replaceChildren();
  if (posts.length === 0) {
    journalStatus.textContent = "A few new notes will be here soon.";
    return;
  }
  journalStatus.textContent = "";
  posts.forEach(post => {
    const article = element("article", "journal-card");
    const imageLink = makeInstagramLink("", "journal-image-link");
    imageLink.setAttribute("aria-label", `See ${post.title} on Instagram`);
    const image = element("img", "journal-image");
    if (post.imageUrl) image.src = post.imageUrl;
    else image.classList.add("image-unavailable");
    image.alt = post.title;
    image.loading = "lazy";
    image.decoding = "async";
    image.addEventListener("error", () => {
      image.removeAttribute("src");
      image.alt = `${post.title} photo is unavailable`;
      image.classList.add("image-unavailable");
    }, { once: true });
    imageLink.append(image);

    const copy = element("div", "journal-card-copy");
    const text = document.createElement("div");
    text.append(element("h3", "", post.title));
    text.append(element("p", "", post.description));
    text.append(makeInstagramLink("View on Instagram ↗", "journal-instagram"));
    copy.append(text, element("span", "journal-category", post.category));
    article.append(imageLink, copy);
    journalGrid.append(article);
  });
}

function renderBag() {
  const currentItems = bag
    .map(entry => ({ ...entry, product: products.find(product => product.id === entry.id) }))
    .filter(entry => entry.product);
  if (currentItems.length !== bag.length) {
    bag = currentItems.map(({ id, quantity }) => ({ id, quantity }));
    saveBag();
  }

  const quantity = currentItems.reduce((total, entry) => total + entry.quantity, 0);
  bagCount.textContent = String(quantity);
  bagOpenButton.setAttribute("aria-label", `Your bag, ${quantity} ${quantity === 1 ? "item" : "items"}`);
  bagItems.replaceChildren();
  bagEmpty.hidden = currentItems.length > 0;
  bagOrderLink.setAttribute("aria-disabled", String(currentItems.length === 0));
  bagOrderLink.classList.toggle("is-disabled", currentItems.length === 0);

  currentItems.forEach(entry => {
    const row = element("article", "bag-row");
    const image = element("img");
    if (entry.product.imageUrl) image.src = entry.product.imageUrl;
    else image.classList.add("image-unavailable");
    image.alt = "";
    image.loading = "lazy";
    image.addEventListener("error", () => image.removeAttribute("src"), { once: true });
    const details = document.createElement("div");
    details.append(element("h3", "", entry.product.title));
    details.append(element("p", "", `${currency.format(entry.product.priceInr)} · Qty ${entry.quantity}`));
    const removeButton = element("button", "bag-remove", "Remove");
    removeButton.type = "button";
    removeButton.addEventListener("click", () => removeFromBag(entry.id));
    row.append(image, details, removeButton);
    bagItems.append(row);
  });
}

function addToBag(productId) {
  const existing = bag.find(entry => entry.id === productId);
  if (existing) existing.quantity += 1;
  else bag.push({ id: productId, quantity: 1 });
  saveBag();
  renderBag();
  bagStatus.textContent = "Added with love. When you message us, mention the pieces in your bag.";
}

function removeFromBag(productId) {
  bag = bag.filter(entry => entry.id !== productId);
  saveBag();
  renderBag();
}

function openBag() {
  returnFocusTarget = document.activeElement;
  bagPanel.hidden = false;
  bagBackdrop.hidden = false;
  document.body.classList.add("bag-open");
  bagOpenButton.setAttribute("aria-expanded", "true");
  document.querySelector("#bag-close").focus();
}

function closeBag() {
  bagPanel.hidden = true;
  bagBackdrop.hidden = true;
  document.body.classList.remove("bag-open");
  bagOpenButton.setAttribute("aria-expanded", "false");
  if (returnFocusTarget instanceof HTMLElement) returnFocusTarget.focus();
}

async function loadStore() {
  setCatalogStatus("Gathering the good things…");
  try {
    const response = await fetch("/api/ms-botique/items", { cache: "no-store" });
    if (!response.ok) throw new Error(`The storefront returned ${response.status}.`);
    const payload = await response.json();
    if (!Array.isArray(payload.items)) throw new Error("The storefront response was incomplete.");
    renderStoreSettings(payload.settings);
    products = payload.items.filter(item => item.kind === "product");
    const posts = payload.items.filter(item => item.kind === "post");
    sampleNotice.hidden = !payload.items.some(item => item.isSample);
    setCatalogStatus(products.length ? "" : "There are no published pieces yet. Follow us on Instagram for a little inspiration.");
    renderFilters();
    renderProducts();
    renderJournal(posts);
    renderBag();
  } catch (error) {
    console.error("MS_Botique could not load its collection.", error);
    setCatalogStatus("We couldn't load the collection just now. Please refresh the page in a moment.");
    journalStatus.textContent = "We couldn't load the journal just now.";
  }
}

productSearch.addEventListener("input", renderProducts);
bagOpenButton.addEventListener("click", openBag);
document.querySelector("#bag-close").addEventListener("click", closeBag);
bagBackdrop.addEventListener("click", closeBag);
bagOrderLink.addEventListener("click", event => {
  if (bag.length === 0) event.preventDefault();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !bagPanel.hidden) closeBag();
});
document.querySelector("#current-year").textContent = String(new Date().getFullYear());
loadStore();
