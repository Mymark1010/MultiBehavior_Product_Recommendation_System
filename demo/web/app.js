"use strict";
/* Sàn thương mại điện tử trực tuyến với gợi ý theo phiên, reset phiên và lịch sử tương tác trong phiên. */

const S = {
  meta: null,
  items: {},
  credit: {},  // itemid -> nguồn ảnh minh họa (null: thẻ tạo tự động)
  creditList: null,
  shop: {
    groups: JSON.parse(localStorage.getItem("shop-groups") || "[]"),
    sessionNo: Math.max(1, parseInt(localStorage.getItem("shop-session-no") || "1", 10) || 1),
    history: JSON.parse(localStorage.getItem("shop-history") || "[]"),
    res: null,
    page: { kind: "home" },
  },
};

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const vnd = (x) => (x == null ? "" : Number(x).toLocaleString("vi-VN") + "₫");
const compact = (n) => (n >= 1000 ? (n / 1000).toFixed(1).replace(".0", "").replace(".", ",") + "k" : String(n));
const img = (id) => `/img/${id}`;
const item = (id) => S.items[id] || { itemid: id, name: `Sản phẩm ${id}`, dept_name: "", color: "#64748b", price: null, n_buy: 0, n_events: 0 };
const BEH = { view: "Xem", addtocart: "Thêm giỏ", transaction: "Mua" };
// Ẩn khỏi thanh điều hướng, ô danh mục và các hàng theo ngành ở trang chủ: Hàng tổng hợp (sản phẩm không có
// categoryid) và các ngành hàng < 100 sản phẩm. Sản phẩm của các ngành này vẫn hiện trong gợi ý, tìm kiếm và
// trang sản phẩm, vì đó là kết quả thật của mô hình.
const HIDDEN_DEPTS = new Set([17, 18, 19, 20, 21, 25]);
const MIN_DEPT_ITEMS = 100;
const isHiddenDept = (deptId) => {
  if (HIDDEN_DEPTS.has(deptId)) return true;
  const d = (S.meta?.departments || []).find((x) => x.id === deptId);
  return d ? d.n_items < MIN_DEPT_ITEMS : false;
};
const visibleDepts = () => (S.meta?.departments || []).filter((d) => !isHiddenDept(d.id));

async function api(path, body) {
  const opt = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opt);
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  if (j.items) Object.assign(S.items, j.items);
  return j;
}

function toast(htmlStr, cls = "") {
  const el = document.createElement("div");
  el.className = `toast ${cls}`;
  el.innerHTML = htmlStr;
  $("toasts").appendChild(el);
  setTimeout(() => { el.style.opacity = "0"; el.style.transition = ".3s"; setTimeout(() => el.remove(), 320); }, 2800);
}

/* ----------------------------------------------------------- thẻ sản phẩm */
/* Trạng thái từng sản phẩm trong phiên, đọc tuần tự theo thời gian: thêm giỏ -> nằm trong giỏ; mua -> rời giỏ và
   được đánh dấu đã mua; thêm giỏ lại sau khi mua -> lại nằm trong giỏ. */
function prefixState(groups) {
  const st = {};
  for (const g of groups) for (const [i, e] of g) {
    const s = (st[i] = st[i] || { seen: true, cart: false, buy: false });
    if (e === "addtocart") s.cart = true;
    if (e === "transaction") { s.buy = true; s.cart = false; }
  }
  return st;
}

const flagHtml = (p) => !p ? "" : p.cart ? '<span class="flag cart">Trong giỏ</span>'
  : p.buy ? '<span class="flag buy">Đã mua</span>' : '<span class="flag">Đã xem</span>';

function pcard(x, opts = {}) {
  const it = item(x.itemid);
  const flag = flagHtml((opts.prefix || {})[x.itemid]);
  return `<div class="pcard" data-item="${x.itemid}" title="${esc(it.name)}">
    <div class="ph"><img src="${img(x.itemid)}" alt="" loading="lazy">${flag}
      <button class="quick" data-quick="${x.itemid}" title="Thêm vào giỏ">+ Giỏ</button></div>
    <div class="body"><div class="nm">${esc(it.name)}</div><div class="price">${vnd(it.price)}</div>
      <div class="sold">${it.n_buy ? `Đã bán ${it.n_buy.toLocaleString("vi-VN")}` : `${compact(it.n_events)} lượt quan tâm`}</div></div></div>`;
}

function carousel(inner) {
  return `<div class="carousel"><button class="car-btn prev" data-scroll="-1" aria-label="Trước">‹</button><div class="strip">${inner}</div>
    <button class="car-btn next" data-scroll="1" aria-label="Sau">›</button></div>`;
}

/* ----------------------------------------------------------- phiên & tương tác */
function saveShop() {
  localStorage.setItem("shop-groups", JSON.stringify(S.shop.groups));
  localStorage.setItem("shop-session-no", String(S.shop.sessionNo));
  localStorage.setItem("shop-history", JSON.stringify(S.shop.history.slice(0, 15)));
}
function shopPrefix() { return prefixState(S.shop.groups); }
function cartItems() {
  return Object.entries(shopPrefix()).filter(([, s]) => s.cart).map(([i]) => +i);
}

let liveSeq = 0;
async function refreshLive() {
  const seq = ++liveSeq;
  setRecsBusy(true);
  let res;
  try {
    res = await api("/api/live", { groups: S.shop.groups, session_no: S.shop.sessionNo });
  } finally {
    if (seq === liveSeq) setRecsBusy(false);
  }
  if (seq !== liveSeq) return null;
  S.shop.res = res;
  renderSessionDrawer();
  renderRecsZone();
  refreshFlags();
  if (S.shop.page.kind === "product") renderProductInfo();
  return res;
}

function refreshFlags() {
  const pre = shopPrefix();
  document.querySelectorAll("#shop-page .pcard").forEach((c) => {
    const p = pre[c.dataset.item], ph = c.querySelector(".ph");
    const old = ph.querySelector(".flag");
    if (old) old.remove();
    if (p) ph.insertAdjacentHTML("beforeend", flagHtml(p));
  });
}

function updateCounters() {
  $("cart-count").textContent = cartItems().length;
  $("fab-steps").textContent = S.shop.groups.length;
  $("fab-session-no").textContent = S.shop.sessionNo;
  $("drawer-session-no").textContent = S.shop.sessionNo;
}

async function startNewSession() {
  const hadSteps = S.shop.groups.length > 0;
  if (hadSteps) {
    const flat = S.shop.groups.flat();
    const nCart = flat.filter(([, e]) => e === "addtocart").length;
    const nBuy = flat.filter(([, e]) => e === "transaction").length;
    S.shop.history.unshift({ no: S.shop.sessionNo, groups: S.shop.groups, nCart, nBuy });
    S.shop.history = S.shop.history.slice(0, 15);
  }
  const maxNo = Math.max(S.shop.sessionNo, ...S.shop.history.map((s) => s.no || 0));
  S.shop.sessionNo = maxNo + 1;
  S.shop.groups = [];
  saveShop();
  updateCounters();
  closeDrawers();
  await refreshLive();
  await go({ kind: "home" });
  toast(hadSteps
    ? `✓ Đã chuyển sang <b>Phiên #${S.shop.sessionNo}</b> · gợi ý bắt đầu mới.`
    : `✓ Đang ở <b>Phiên #${S.shop.sessionNo}</b> (phiên mới).`, "ok");
}

async function restorePastSession(idx) {
  const rec = S.shop.history[idx];
  if (!rec) return;
  S.shop.groups = JSON.parse(JSON.stringify(rec.groups));
  S.shop.sessionNo = rec.no;
  saveShop();
  updateCounters();
  await refreshLive();
  toast(`Đã mở lại <b>Phiên #${rec.no}</b> (${rec.groups.length} tương tác).`);
}

async function act(itemid, event) {
  S.shop.groups.push([[itemid, event]]);
  saveShop();
  updateCounters();
  if (event === "addtocart") {
    const b = $("cart-count").parentElement;
    b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump");
  }
  const res = await refreshLive();
  const nm = esc(item(itemid).name);
  if (event === "addtocart") toast(`✓ Đã thêm <b>${nm}</b> vào giỏ hàng`, "ok");
  if (event === "transaction") orderDone([itemid]);
  return res;
}

async function checkout() {
  const cart = cartItems();
  if (!cart.length) return;
  S.shop.groups.push(cart.map((i) => [i, "transaction"]));
  saveShop();
  updateCounters();
  closeDrawers();
  await refreshLive();
  orderDone(cart);
}

function orderDone(ids) {
  const total = ids.reduce((a, i) => a + (item(i).price || 0), 0);
  openModal(`<div class="order-ok"><div class="big">🎉</div><h2>Đặt hàng thành công</h2>
    <div class="order-items">${ids.map((i) => `<img src="${img(i)}" title="${esc(item(i).name)}">`).join("")}</div>
    <p>${ids.length} sản phẩm · tổng thanh toán <b style="color:var(--price)">${vnd(total)}</b></p>
    <p class="muted small">Cảm ơn bạn đã mua sắm tại Phiên Chợ Số. Danh sách gợi ý đã được cập nhật theo đơn hàng của bạn.</p>
    <div class="actions" style="justify-content:center;gap:8px;display:flex;flex-wrap:wrap">
      <button class="btn primary" data-close>Tiếp tục mua sắm</button>
      <button class="btn" data-new-session>↻ Sang phiên mới</button>
    </div></div>`);
}

/* ----------------------------------------------------------- gợi ý */
/* Hai ô gợi ý theo thiết kế triển khai (chỉ là quy tắc hiển thị, thứ tự do mô hình quyết định):
   Ô 1 = Reranker strong (khả năng thêm giỏ / mua), bỏ món đã mua mà chưa thêm giỏ lại;
   Ô 2 = Reranker next, bỏ món đã có trong phiên và món đã nằm ở Ô 1; thiếu thì bù Popularity. */
function recLists() {
  const res = S.shop.res;
  if (!res) return null;
  if (res.empty) return { strong: res.lists.popularity.slice(0, 20), next: [] };
  const pre = shopPrefix();
  const strong = res.lists["strong/behavior_features"].filter((x) => !(pre[x.itemid] && pre[x.itemid].buy && !pre[x.itemid].cart));
  const taken = new Set(strong.map((x) => x.itemid));
  const next = [];
  for (const x of [...res.lists["next/behavior_features"], ...res.lists.popularity]) {
    if (next.length >= 20) break;
    if (pre[x.itemid] || taken.has(x.itemid)) continue;
    taken.add(x.itemid);
    next.push(x);
  }
  return { strong, next };
}

function recSection(task, lists) {
  const res = S.shop.res;
  const title = task === "strong" ? "🛍️ Có thể bạn sẽ mua" : "✨ Có thể bạn cũng thích";
  const sub = task === "strong" ? "Sản phẩm bạn có khả năng thêm giỏ hoặc mua" : "Sản phẩm khác bạn có thể xem tiếp";
  if (!lists) return `<div class="section recs"><div class="section-head"><h3>${title}</h3></div>
    <div class="skeleton">${"<i></i>".repeat(6)}</div></div>`;
  const list = lists[task];
  if (!list.length) return "";
  const prefix = shopPrefix();
  return `<div class="section recs"><div class="section-head"><h3>${res.empty ? "🔥 Sản phẩm nổi bật" : title}</h3>
    <span class="muted small">${res.empty ? "Phiên chưa có tương tác: xếp theo độ phổ biến" : sub}</span></div>
    ${carousel(list.map((x) => pcard(x, { prefix })).join(""))}</div>`;
}

function renderRecsZone() {
  const z = $("recs-zone");
  if (!z) return;
  const show = S.shop.page.kind !== "home" || S.shop.groups.length;
  const lists = recLists();
  z.innerHTML = show ? recSection("strong", lists) + recSection("next", lists) : "";
}

function setRecsBusy(on) { const z = $("recs-zone"); if (z) z.classList.toggle("busy", on); }

/* ----------------------------------------------------------- các trang cửa hàng */
function deptBar() {
  const p = S.shop.page;
  $("dept-bar").innerHTML = `<button class="dept-chip ${p.kind === "home" ? "active" : ""}" data-go="home">🏠 Trang chủ</button>` +
    visibleDepts().map((d) => `<button class="dept-chip ${p.kind === "dept" && p.id === d.id ? "active" : ""}" data-dept="${d.id}">${d.emoji} ${esc(d.name)}</button>`).join("");
}

const deptIcon = (d) => (d.cover && S.meta.n_photos ? `<img src="${d.cover}" alt="" loading="lazy">` : d.emoji);
const grid = (ids) => `<div class="grid">${ids.map((i) => pcard({ itemid: i }, { prefix: shopPrefix() })).join("")}</div>`;
const strip = (ids) => carousel(ids.map((i) => pcard({ itemid: i }, { prefix: shopPrefix() })).join(""));

function pageUrl(p) {
  const q = new URLSearchParams();
  if (p.kind === "product") q.set("item", p.id);
  if (p.kind === "dept") { q.set("dept", p.id); if (p.pageNo) q.set("page", p.pageNo); }
  if (p.kind === "search") q.set("q", p.q);
  const s = q.toString();
  return s ? `?${s}` : "/";
}

async function renderShopPage(fetchData = true) {
  const p = S.shop.page, box = $("shop-page");
  deptBar();
  const url = p.kind === "home" ? "/api/home" : p.kind === "dept" ? `/api/department?id=${p.id}&page=${p.pageNo || 0}`
    : p.kind === "search" ? `/api/search?q=${encodeURIComponent(p.q)}` : null;
  if (url && (fetchData || !p.data)) {
    const data = await api(url);
    if (S.shop.page !== p) return;
    p.data = data;
  }
  if (p.kind === "home") {
    const d = p.data;
    const best = d.bestsellers;
    const rows = d.rows.filter((r) => !isHiddenDept(r.dept.id));
    const depts = visibleDepts();
    box.innerHTML = `<div class="hero"><div>
        <h1>Mua sắm tiện lợi, gợi ý đúng sản phẩm bạn cần</h1>
        <p>Khám phá hàng chục nghìn sản phẩm thuộc ${depts.length} ngành hàng. Danh sách gợi ý tự động cập nhật ngay theo từng sản phẩm bạn xem, thêm giỏ và đặt mua.</p>
        <div class="cta"><button class="btn white" data-scrollto="cats">Khám phá ngay</button></div>
        <div class="steps-how"><span>① Xem sản phẩm</span><span>② Thêm vào giỏ</span><span>③ Thanh toán nhanh</span></div>
      </div><div class="hero-collage">${best.slice(0, 6).map((i) => `<img src="${img(i)}" alt="">`).join("")}</div></div>
      <div id="recs-zone" class="loading-zone"></div>
      <div class="section" id="cats"><div class="section-head"><h3>Danh mục ngành hàng</h3></div><div class="tiles">
        ${depts.map((x) => `<div class="tile" data-dept="${x.id}"><div class="ic">${deptIcon(x)}</div>
          <div class="nm">${esc(x.name)}</div><div class="n">${x.n_items.toLocaleString("vi-VN")} sản phẩm</div></div>`).join("")}</div></div>
      <div class="section"><div class="section-head"><h3>🔥 Sản phẩm bán chạy</h3></div>${strip(best.slice(0, 20))}</div>
      ${rows.map((r) => `<div class="section"><div class="section-head"><h3>${r.dept.emoji} ${esc(r.dept.name)}</h3>
        <a href="#" data-dept="${r.dept.id}">Xem tất cả ${r.dept.n_items.toLocaleString("vi-VN")} →</a></div>${strip(r.items)}</div>`).join("")}`;
    renderRecsZone();
  } else if (p.kind === "dept") {
    if (isHiddenDept(p.id)) { await go({ kind: "home" }); return; }
    const d = p.data;
    box.innerHTML = `<div class="dept-banner" style="background:linear-gradient(120deg, ${d.dept.color}, ${d.dept.color}cc)"><div class="ic">${deptIcon(d.dept)}</div>
      <div><h2>${esc(d.dept.name)}</h2><div style="opacity:.9">${d.dept.n_items.toLocaleString("vi-VN")} sản phẩm · ${d.dept.n_leaf_categories} nhóm danh mục</div></div></div>
      <div class="section">${grid(d.ids)}<div class="pager"><button class="btn" data-page="${d.page - 1}" ${d.page ? "" : "disabled"}>‹ Trước</button>
      <span>Trang ${d.page + 1} / ${d.pages}</span><button class="btn" data-page="${d.page + 1}" ${d.page + 1 < d.pages ? "" : "disabled"}>Sau ›</button></div></div>`;
  } else if (p.kind === "search") {
    const ids = p.data.ids;
    box.innerHTML = `<div class="section"><div class="section-head"><h3>Kết quả cho “${esc(p.q)}”<span class="sub">${ids.length} sản phẩm</span></h3></div>
      ${ids.length ? grid(ids) : '<p class="muted">Không tìm thấy sản phẩm phù hợp. Hãy thử “tai nghe”, “váy”, “sofa” hoặc nhập mã sản phẩm.</p>'}</div>`;
  } else if (p.kind === "product") {
    box.innerHTML = `<div class="section" id="product-info"></div><div id="recs-zone" class="loading-zone"></div>`;
    renderProductInfo();
    renderRecsZone();
  }
}

function renderProductInfo() {
  const box = $("product-info");
  if (!box) return;
  const id = S.shop.page.id, it = item(id), st = shopPrefix()[id] || {};
  const status = st.cart ? '<div class="status-note">🛒 Sản phẩm đang nằm trong giỏ hàng của bạn.</div>'
    : st.buy ? '<div class="status-note bought">✓ Bạn đã mua sản phẩm này trong phiên hiện tại.</div>' : "";
  const dept = isHiddenDept(it.dept) ? esc(it.dept_name) : `<a data-dept="${it.dept}">${esc(it.dept_name)}</a>`;
  box.innerHTML = `<div class="product"><div class="gallery"><img src="${img(id)}" alt="${esc(it.name)}">
      <div class="photo-credit">${creditLine(S.credit[id])}</div></div>
    <div><div class="crumbs"><a data-go="home">Trang chủ</a> › ${dept} › ${esc(it.type || "")}</div>
      <h1>${esc(it.name)}</h1>
      <div class="stats"><span>Đã bán <b>${(it.n_buy || 0).toLocaleString("vi-VN")}</b></span><span><b>${(it.n_cart || 0).toLocaleString("vi-VN")}</b> lượt thêm giỏ</span>
        <span><b>${(it.n_events || 0).toLocaleString("vi-VN")}</b> lượt quan tâm</span></div>
      <div class="price-box"><span class="p">${vnd(it.price)}</span></div>
      <table class="info-table">
        <tr><td>Mã sản phẩm</td><td><b>#${id}</b></td></tr>
        <tr><td>Ngành hàng</td><td>${esc(it.dept_name || "")}</td></tr>
        <tr><td>Loại sản phẩm</td><td>${esc(it.subcategory || it.type || "")}</td></tr></table>
      <div class="actions"><button class="btn cart" data-act="addtocart" data-id="${id}">🛒 Thêm vào giỏ hàng</button>
        <button class="btn buy" data-act="transaction" data-id="${id}">Mua ngay</button></div>${status}</div></div>`;
}

function creditLine(c) {
  if (c === undefined) return "";
  if (!c) return "Ảnh minh họa tạo tự động (không dùng ảnh chụp).";
  const lic = c.license_url ? `<a href="${esc(c.license_url)}" target="_blank" rel="noopener">${esc(c.license)}</a>` : esc(c.license);
  return `Ảnh minh họa: <a href="${esc(c.landing)}" target="_blank" rel="noopener">${esc(c.title)}</a>`
    + `${c.creator ? ` · ${esc(c.creator)}` : ""} · ${lic} · ${esc(c.source)}`;
}

async function loadCredit(id) {
  if (id in S.credit) return;
  const r = await api(`/api/item?id=${id}`);
  S.credit[id] = r.credit || null;
  if (S.shop.page.kind === "product" && S.shop.page.id === id) renderProductInfo();
}

async function openCredits() {
  if (!S.creditList) S.creditList = await api("/api/credits");
  const c = S.creditList;
  openModal(`<h2>Nguồn ảnh &amp; giấy phép</h2>
    <p class="small">${esc(S.meta.disclaimer)}</p>
    <p class="small muted">${c.photos.length} ảnh minh họa từ Wikimedia Commons, Open Food Facts và Open Beauty Facts, dùng theo giấy phép ghi bên cạnh từng ảnh.${c.n_excluded ? ` ${c.n_excluded} ảnh đã tải nhưng bị loại vì không khớp loại sản phẩm hoặc không phù hợp.` : ""}</p>
    <div class="credits">${c.photos.map((ph) => `<div><b>${esc(ph.file)}</b> · <a href="${esc(ph.landing)}" target="_blank" rel="noopener">${esc(ph.title)}</a>`
      + `${ph.creator ? ` · ${esc(ph.creator)}` : ""} · ${esc(ph.license)}</div>`).join("")}</div>`);
}

async function go(page, { push = true, log = true } = {}) {
  S.shop.page = page;
  if (push) history.pushState({ page: { ...page, data: undefined } }, "", pageUrl(page));
  window.scrollTo({ top: 0 });
  if (page.kind === "product") {
    if (!S.items[page.id]) await api(`/api/search?q=${page.id}`);
    loadCredit(page.id).catch(() => {});
    await renderShopPage(false);
    if (log) await act(page.id, "view");
    return;
  }
  await renderShopPage(true);
}

/* ----------------------------------------------------------- ngăn kéo */
function openDrawer(which) {
  closeDrawers();
  if (which === "cart") renderCart();
  if (which === "session") renderSessionDrawer();
  $(`${which}-drawer`).hidden = false;
  $("scrim").hidden = false;
}
function closeDrawers() {
  for (const d of ["cart-drawer", "session-drawer"]) $(d).hidden = true;
  $("scrim").hidden = true;
  $("modal").hidden = true;
}

function renderCart() {
  const cart = cartItems();
  if (!cart.length) {
    $("cart-body").innerHTML = `<div class="empty-cart"><div class="big">🛒</div><p>Giỏ hàng trống.</p>
      <button class="btn primary" data-close data-go="home">Tiếp tục mua sắm</button></div>`;
    return;
  }
  const total = cart.reduce((a, i) => a + (item(i).price || 0), 0);
  $("cart-body").innerHTML = cart.map((i) => `<div class="cart-line" data-item="${i}"><img src="${img(i)}" alt="">
      <div><div>${esc(item(i).name)}</div><div class="muted small">${esc(item(i).dept_name)}</div><div class="p">${vnd(item(i).price)}</div></div></div>`).join("") +
    `<div class="cart-total"><span>Tổng (${cart.length} sản phẩm)</span><b>${vnd(total)}</b></div>
    <button class="btn primary wide" id="checkout" style="padding:12px;font-size:15px">Thanh toán</button>`;
}

function renderSessionDrawer() {
  const g = S.shop.groups;
  $("live-steps").innerHTML = g.length ? g.map((grp) => `<li>${grp.map(([i, e]) => `<div class="li" data-item="${i}" style="cursor:pointer"><img src="${img(i)}" alt="">
      <span><span class="badge b-${e}">${BEH[e]}</span> ${esc(item(i).name)}</span></div>`).join("")}</li>`).join("")
    : '<li class="muted" style="list-style:none;margin-left:-22px">Chưa có tương tác nào trong phiên này.</li>';
  const past = S.shop.history || [];
  $("past-sessions").innerHTML = past.length ? `<div class="past-sessions">
    <div class="panel-title" style="margin-top:14px">Các phiên trước đã thử (${past.length})</div>
    ${past.map((s, idx) => `<div class="past-row">
      <span><b>Phiên #${s.no}</b> · ${s.groups.length} bước${s.nCart ? ` · 🛒${s.nCart}` : ""}${s.nBuy ? ` · ✓${s.nBuy}` : ""}</span>
      <button class="btn small" data-restore-session="${idx}">Mở lại</button>
    </div>`).join("")}</div>` : "";
  updateCounters();
}

function openModal(htmlStr) { $("modal-body").innerHTML = htmlStr; $("modal").hidden = false; }

/* ----------------------------------------------------------- sự kiện */
document.addEventListener("click", async (ev) => {
  const el = ev.target.closest("[data-quick],[data-scroll],[data-scrollto],[data-open],[data-close],[data-item],[data-dept],[data-go],[data-act],[data-page],[data-new-session],[data-restore-session],#checkout");
  if (!el) return;
  if (el.tagName === "A") ev.preventDefault();
  try {
    if ("newSession" in el.dataset) { await startNewSession(); return; }
    if (el.dataset.restoreSession !== undefined) { await restorePastSession(+el.dataset.restoreSession); return; }
    if (el.dataset.quick) { ev.stopPropagation(); await act(+el.dataset.quick, "addtocart"); }
    else if (el.dataset.scroll) {
      const s = el.parentElement.querySelector(".strip");
      s.scrollBy({ left: +el.dataset.scroll * s.clientWidth * 0.85 });
    } else if (el.dataset.scrollto) $(el.dataset.scrollto).scrollIntoView({ block: "start" });
    else if (el.dataset.open) openDrawer(el.dataset.open);
    else if ("close" in el.dataset) {
      closeDrawers();
      if (el.dataset.go === "product") await go({ kind: "product", id: +el.dataset.id });
      else if (el.dataset.go === "home") await go({ kind: "home" });
    } else if (el.dataset.item) {
      closeDrawers();
      await go({ kind: "product", id: +el.dataset.item });
    } else if (el.dataset.dept) {
      closeDrawers();
      await go({ kind: "dept", id: +el.dataset.dept, pageNo: 0 });
    } else if (el.dataset.go === "home") await go({ kind: "home" });
    else if (el.dataset.act) await act(+el.dataset.id, el.dataset.act);
    else if (el.dataset.page) await go({ ...S.shop.page, data: undefined, pageNo: +el.dataset.page });
    else if (el.id === "checkout") await checkout();
  } catch (e) { toast(`⚠ ${esc(e.message)}`); }
});

window.addEventListener("popstate", async (e) => {
  const st = e.state || {};
  if (st.page) await go(st.page, { push: false, log: false });
});

$("reset-session").onclick = async () => {
  S.shop.groups = []; S.shop.history = []; S.shop.sessionNo = 1;
  saveShop(); updateCounters(); closeDrawers();
  await refreshLive(); await go({ kind: "home" });
  toast("Đã xóa toàn bộ lịch sử phiên và đưa về Phiên #1.");
};
$("scrim").onclick = closeDrawers;
$("open-credits").onclick = (e) => { e.preventDefault(); openCredits().catch((err) => toast(`⚠ ${esc(err.message)}`)); };
$("search-form").onsubmit = async (e) => {
  e.preventDefault();
  const q = $("search-input").value.trim();
  if (!q) return;
  await go({ kind: "search", q });
};
$("modal-close").onclick = () => { $("modal").hidden = true; };
$("modal").onclick = (e) => { if (e.target.id === "modal") $("modal").hidden = true; };
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawers(); });

(async function init() {
  S.meta = await api("/api/meta");
  $("store-name").textContent = S.meta.store;
  $("footer-tagline").textContent = S.meta.tagline;
  $("footer-disclaimer").textContent = S.meta.disclaimer;
  updateCounters();
  const q = new URLSearchParams(location.search);
  const page = q.get("item") ? { kind: "product", id: +q.get("item") }
    : q.get("dept") ? { kind: "dept", id: +q.get("dept"), pageNo: +(q.get("page") || 0) }
    : q.get("q") ? { kind: "search", q: q.get("q") } : { kind: "home" };
  history.replaceState({ page }, "", pageUrl(page));
  await refreshLive();
  if (q.get("open")) openDrawer(q.get("open"));
  await go(page, { push: false, log: page.kind === "product" });
})();
