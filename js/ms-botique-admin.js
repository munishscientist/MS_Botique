const loginPanel = document.querySelector("#admin-login-panel");
const dashboard = document.querySelector("#admin-dashboard");
const loginForm = document.querySelector("#admin-login-form");
const loginStatus = document.querySelector("#login-status");
const inventoryStatus = document.querySelector("#inventory-status");
const inventory = document.querySelector("#admin-inventory");
const itemForm = document.querySelector("#item-form");
const itemKind = document.querySelector("#item-kind");
const priceFields = document.querySelector("#price-fields");
const priceInput = document.querySelector("#item-price");
const originalPriceInput = document.querySelector("#item-original-price");
const editorTitle = document.querySelector("#editor-title");
const editorStatus = document.querySelector("#editor-status");
const saveButton = document.querySelector("#save-item");
const cancelEditButton = document.querySelector("#cancel-edit");
const settingsForm = document.querySelector("#settings-form");
const settingsStatus = document.querySelector("#settings-status");
const settingsSaveButton = document.querySelector("#save-settings");
const csrfToken = { value: "" };
let items = [];
let activeFilter = "all";
let editingId = "";

function element(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function apiRequest(url, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body) headers.set("Content-Type", "application/json");
  if (options.method && options.method !== "GET") headers.set("X-CSRF-Token", csrfToken.value);
  const response = await fetch(url, { ...options, headers, cache: "no-store" });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || `The server returned ${response.status}.`);
  return payload;
}

function setAdminStatus(node, message) {
  node.textContent = message;
}

function showDashboard(token) {
  csrfToken.value = token || "";
  loginPanel.hidden = true;
  dashboard.hidden = false;
  loadItems();
  loadSettings();
}

async function checkSession() {
  try {
    const session = await apiRequest("/api/admin/session");
    if (session.authenticated && session.csrfToken) showDashboard(session.csrfToken);
  } catch (error) {
    console.error("MS_Botique could not check the admin session.", error);
    setAdminStatus(loginStatus, "We couldn't check your sign-in. Refresh the page to try again.");
  }
}

loginForm.addEventListener("submit", async event => {
  event.preventDefault();
  const password = new FormData(loginForm).get("password");
  setAdminStatus(loginStatus, "Signing in…");
  try {
    const session = await apiRequest("/api/admin/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    });
    showDashboard(session.csrfToken);
  } catch (error) {
    console.error("MS_Botique admin sign-in failed.", error);
    setAdminStatus(loginStatus, error.message);
  }
});

document.querySelector("#admin-logout").addEventListener("click", async () => {
  try {
    await apiRequest("/api/admin/logout", { method: "POST" });
    csrfToken.value = "";
    items = [];
    dashboard.hidden = true;
    loginPanel.hidden = false;
    loginForm.reset();
    setAdminStatus(loginStatus, "You are signed out.");
  } catch (error) {
    console.error("MS_Botique admin sign-out failed.", error);
    setAdminStatus(inventoryStatus, `Couldn't sign out: ${error.message}`);
  }
});

async function loadItems() {
  setAdminStatus(inventoryStatus, "Loading your collection…");
  try {
    const payload = await apiRequest("/api/admin/ms-botique/items");
    if (!Array.isArray(payload.items)) throw new Error("The collection response was incomplete.");
    items = payload.items;
    renderItems();
  } catch (error) {
    console.error("MS_Botique items could not be loaded.", error);
    setAdminStatus(inventoryStatus, `${error.message} Refresh the page or sign in again.`);
  }
}

const settingsFields = [
  "heroTitle",
  "heroAccent",
  "heroDescription",
  "contactPhone",
  "contactWhatsApp",
  "contactEmail",
  "contactLocation",
];

async function loadSettings() {
  setAdminStatus(settingsStatus, "Loading homepage and contact details…");
  try {
    const payload = await apiRequest("/api/admin/ms-botique/settings");
    if (!payload.settings || typeof payload.settings !== "object") {
      throw new Error("The storefront settings response was incomplete.");
    }
    settingsFields.forEach(name => {
      settingsForm.elements.namedItem(name).value = payload.settings[name] || "";
    });
    setAdminStatus(settingsStatus, "");
  } catch (error) {
    console.error("MS_Botique storefront settings could not be loaded.", error);
    setAdminStatus(settingsStatus, `${error.message} Refresh the page or sign in again.`);
  }
}

settingsForm.addEventListener("submit", async event => {
  event.preventDefault();
  settingsSaveButton.disabled = true;
  setAdminStatus(settingsStatus, "Saving your homepage and contact details…");
  const data = new FormData(settingsForm);
  const settings = Object.fromEntries(settingsFields.map(name => [name, data.get(name)]));
  try {
    await apiRequest("/api/admin/ms-botique/settings", {
      method: "PUT",
      body: JSON.stringify(settings),
    });
    setAdminStatus(settingsStatus, "Saved. Your public storefront has been updated.");
  } catch (error) {
    console.error("MS_Botique storefront settings could not be saved.", error);
    setAdminStatus(settingsStatus, error.message);
  } finally {
    settingsSaveButton.disabled = false;
  }
});

function renderItems() {
  const visibleItems = activeFilter === "all" ? items : items.filter(item => item.kind === activeFilter);
  inventory.replaceChildren();
  if (!visibleItems.length) {
    inventory.append(element("p", "inventory-empty", "Nothing here just yet. Add a product or post using the form."));
    setAdminStatus(inventoryStatus, "");
    return;
  }

  visibleItems.forEach(item => inventory.append(makeInventoryCard(item)));
  setAdminStatus(inventoryStatus, `${items.length} ${items.length === 1 ? "item" : "items"} · edits save on the website server`);
}

function makeInventoryCard(item) {
  const card = element("article", "inventory-card");
  const image = element("img");
  if (item.imageUrl) image.src = item.imageUrl;
  else image.classList.add("image-unavailable");
  image.alt = "";
  image.loading = "lazy";
  image.addEventListener("error", () => image.removeAttribute("src"), { once: true });
  const copy = document.createElement("div");
  copy.append(element("h3", "", item.title));
  const price = item.kind === "product" ? ` · ₹${Number(item.priceInr).toLocaleString("en-IN")}` : "";
  copy.append(element("p", "", `${item.kind === "product" ? "Product" : "Instagram post"} · ${item.category}${price}`));
  const badges = element("div", "inventory-meta");
  badges.append(element("span", `inventory-badge${item.isPublished ? "" : " draft"}`, item.isPublished ? "Published" : "Draft"));
  if (item.isSample) badges.append(element("span", "inventory-badge preview", "Preview sample"));
  if (item.isFeatured) badges.append(element("span", "inventory-badge", "Featured"));
  copy.append(badges);

  const actions = element("div", "inventory-actions");
  const edit = element("button", "", "Edit");
  edit.type = "button";
  edit.dataset.action = "edit";
  edit.dataset.itemId = item.id;
  const remove = element("button", "", "Delete");
  remove.type = "button";
  remove.dataset.action = "delete";
  remove.dataset.itemId = item.id;
  actions.append(edit, remove);
  card.append(image, copy, actions);
  return card;
}

function updatePriceFields() {
  const isProduct = itemKind.value === "product";
  priceFields.hidden = !isProduct;
  priceInput.required = isProduct;
  priceInput.disabled = !isProduct;
  originalPriceInput.disabled = !isProduct;
}

function resetEditor() {
  editingId = "";
  itemForm.reset();
  itemKind.value = "product";
  document.querySelector("#item-category").value = "Mehndi & clips";
  document.querySelector("#item-order").value = "0";
  document.querySelector("#item-published").checked = true;
  editorTitle.textContent = "Add a piece";
  saveButton.replaceChildren(document.createTextNode("Save item "), element("span", "", "→"));
  cancelEditButton.hidden = true;
  setAdminStatus(editorStatus, "");
  updatePriceFields();
}

function editItem(item) {
  editingId = item.id;
  itemKind.value = item.kind;
  document.querySelector("#item-title").value = item.title;
  priceInput.value = item.priceInr ?? "";
  originalPriceInput.value = item.originalPriceInr ?? "";
  document.querySelector("#item-category").value = item.category;
  document.querySelector("#item-image").value = item.imageUrl;
  document.querySelector("#item-description").value = item.description;
  document.querySelector("#item-order").value = String(item.sortOrder);
  document.querySelector("#item-published").checked = item.isPublished;
  document.querySelector("#item-featured").checked = item.isFeatured;
  editorTitle.textContent = "Edit this item";
  saveButton.replaceChildren(document.createTextNode("Save changes "), element("span", "", "→"));
  cancelEditButton.hidden = false;
  setAdminStatus(editorStatus, item.isSample ? "This is preview content. Saving your changes removes its preview label." : "");
  updatePriceFields();
  document.querySelector("#item-title").focus();
}

function formPayload() {
  const data = new FormData(itemForm);
  const isProduct = data.get("kind") === "product";
  return {
    kind: data.get("kind"),
    title: data.get("title"),
    description: data.get("description"),
    priceInr: isProduct ? Number(data.get("priceInr")) : null,
    originalPriceInr: isProduct && data.get("originalPriceInr") ? Number(data.get("originalPriceInr")) : null,
    imageUrl: data.get("imageUrl"),
    category: data.get("category"),
    isPublished: document.querySelector("#item-published").checked,
    isFeatured: document.querySelector("#item-featured").checked,
    sortOrder: Number(data.get("sortOrder")),
  };
}

itemForm.addEventListener("submit", async event => {
  event.preventDefault();
  saveButton.disabled = true;
  setAdminStatus(editorStatus, editingId ? "Saving your changes…" : "Adding your item…");
  const url = editingId
    ? `/api/admin/ms-botique/items/${encodeURIComponent(editingId)}`
    : "/api/admin/ms-botique/items";
  try {
    await apiRequest(url, {
      method: editingId ? "PUT" : "POST",
      body: JSON.stringify(formPayload()),
    });
    resetEditor();
    setAdminStatus(editorStatus, "Saved. Your storefront has the latest details.");
    await loadItems();
  } catch (error) {
    console.error("MS_Botique item could not be saved.", error);
    setAdminStatus(editorStatus, error.message);
  } finally {
    saveButton.disabled = false;
  }
});

inventory.addEventListener("click", async event => {
  const button = event.target.closest("button[data-action]");
  if (!button) return;
  const item = items.find(entry => entry.id === button.dataset.itemId);
  if (!item) return;

  if (button.dataset.action === "edit") {
    editItem(item);
    document.querySelector("#item-form").scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }
  if (button.dataset.action !== "delete" || !window.confirm(`Delete "${item.title}" from your store?`)) return;

  button.disabled = true;
  setAdminStatus(inventoryStatus, `Removing “${item.title}”…`);
  try {
    await apiRequest(`/api/admin/ms-botique/items/${encodeURIComponent(item.id)}`, { method: "DELETE" });
    if (editingId === item.id) resetEditor();
    await loadItems();
    setAdminStatus(inventoryStatus, "Item removed from the store.");
  } catch (error) {
    console.error("MS_Botique item could not be deleted.", error);
    setAdminStatus(inventoryStatus, error.message);
    button.disabled = false;
  }
});

document.querySelector("#editor-reset").addEventListener("click", resetEditor);
cancelEditButton.addEventListener("click", resetEditor);
itemKind.addEventListener("change", updatePriceFields);
document.querySelectorAll("[data-admin-filter]").forEach(button => {
  button.addEventListener("click", () => {
    activeFilter = button.dataset.adminFilter;
    document.querySelectorAll("[data-admin-filter]").forEach(filterButton => {
      const selected = filterButton === button;
      filterButton.classList.toggle("active", selected);
      filterButton.setAttribute("aria-pressed", String(selected));
    });
    renderItems();
  });
});

updatePriceFields();
checkSession();
