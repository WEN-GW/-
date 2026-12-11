'use strict';

const state = {
  categories: [],
  activeCat: null,
  cart: new Map(),
  channel: 'dine_in',
  servicePct: 10,
  lastOrderId: null,
};

const $ = (id) => document.getElementById(id);

/** 分转字符串：8800 -> "HK$88.00" */
function fmtMoney(cents) {
  const sign = cents < 0 ? '-' : '';
  const v = Math.abs(cents);
  return `${sign}HK$${Math.floor(v / 100)}.${String(v % 100).padStart(2, '0')}`;
}

let toastTimer = null;
function toast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2200);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  // 会话过期（12 小时）后接口返回 401：直接回登录页，登录完回到当前页
  if (res.status === 401) {
    location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search);
    throw new Error('登入已過期，請重新登入');
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data?.error?.message || `請求失敗 (${res.status})`;
    throw new Error(msg);
  }
  return data;
}

function renderTabs() {
  const box = $('tabs');
  box.innerHTML = '';
  state.categories.forEach((cat) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tab' + (cat.id === state.activeCat ? ' is-active' : '');
    btn.textContent = cat.name_zh;
    btn.onclick = () => {
      state.activeCat = cat.id;
      renderTabs();
      renderGrid();
    };
    box.appendChild(btn);
  });
}

function renderGrid() {
  const grid = $('grid');
  const cat = state.categories.find((c) => c.id === state.activeCat);
  grid.innerHTML = '';
  if (!cat) return;

  cat.items.forEach((item) => {
    // 用 DOM API 而不是拼 HTML 字符串，天然防 XSS
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'item' + (item.is_available ? '' : ' is-off');

    const name = document.createElement('div');
    name.className = 'item-name';
    name.textContent = item.name_zh;

    const en = document.createElement('div');
    en.className = 'item-en';
    en.textContent = item.name_en;

    const price = document.createElement('div');
    price.className = 'item-price';
    price.textContent = fmtMoney(item.price_cents);

    card.append(name, en, price);
    card.onclick = () => addToCart(item);
    grid.appendChild(card);
  });
}

function renderCart() {
  const list = $('cart-list');
  list.innerHTML = '';

  let subtotal = 0;
  let count = 0;
  state.cart.forEach((line) => {
    subtotal += line.price_cents * line.qty;
    count += line.qty;

    const li = document.createElement('li');
    li.className = 'line';

    const info = document.createElement('div');
    const nm = document.createElement('div');
    nm.className = 'line-name';
    nm.textContent = line.name;
    const sub = document.createElement('div');
    sub.className = 'line-sub';
    sub.textContent = `${fmtMoney(line.price_cents)} × ${line.qty} = ${fmtMoney(line.price_cents * line.qty)}`;
    info.append(nm, sub);

    const step = document.createElement('div');
    step.className = 'stepper';

    const minus = document.createElement('button');
    minus.type = 'button';
    minus.textContent = '−';
    minus.onclick = () => changeQty(line.id, -1);

    const qty = document.createElement('span');
    qty.className = 'qty';
    qty.textContent = line.qty;

    const plus = document.createElement('button');
    plus.type = 'button';
    plus.textContent = '+';
    plus.onclick = () => changeQty(line.id, +1);

    step.append(minus, qty, plus);
    li.append(info, step);
    list.appendChild(li);
  });

  // 服务费算法与后端保持一致
  const service = state.channel === 'dine_in'
    ? Math.floor((subtotal * state.servicePct + 50) / 100)
    : 0;

  $('subtotal').textContent = fmtMoney(subtotal);
  $('service').textContent = fmtMoney(service);
  $('service-row').style.display = state.channel === 'dine_in' ? 'flex' : 'none';
  $('total').textContent = fmtMoney(subtotal + service);
  $('cart-count').textContent = `${count} 件`;
  $('cart-empty').style.display = count === 0 ? 'block' : 'none';
  $('submit-btn').disabled = count === 0;
}

function addToCart(item) {
  const line = state.cart.get(item.id);
  if (line) {
    if (line.qty >= 99) return toast('單項最多 99 份');
    line.qty += 1;
  } else {
    state.cart.set(item.id, {
      id: item.id,
      name: item.name_zh,
      price_cents: item.price_cents,
      qty: 1,
    });
  }
  renderCart();
}

function changeQty(itemId, delta) {
  const line = state.cart.get(itemId);
  if (!line) return;
  line.qty += delta;
  if (line.qty <= 0) state.cart.delete(itemId);
  if (line.qty > 99) line.qty = 99;
  renderCart();
}

function clearCart() {
  state.cart.clear();
  $('note').value = '';
  renderCart();
}

async function submitOrder() {
  const btn = $('submit-btn');
  if (state.cart.size === 0) return;

  const payload = {
    channel: state.channel,
    payment_method: $('payment').value,
    note: $('note').value.trim(),
    items: [...state.cart.values()].map((l) => ({ item_id: l.id, qty: l.qty })),
  };

  btn.disabled = true;
  btn.textContent = '處理中…';
  try {
    const { order } = await api('/api/orders', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    state.lastOrderId = order.id;
    $('modal-token').textContent = order.token_no;
    $('modal-meta').innerHTML =
      `單號 ${order.order_no}<br>` +
      `${order.channel === 'dine_in' ? '堂食' : '外賣'} · 應收 ${fmtMoney(order.total_cents)}`;
    $('modal').hidden = false;
    clearCart();
  } catch (err) {
    toast(err.message || '落單失敗，請重試');
  } finally {
    btn.disabled = state.cart.size === 0;
    btn.textContent = '落 單';
  }
}

async function loadMenu() {
  if (window.IPOS && typeof window.IPOS.servicePct === 'number') {
    state.servicePct = window.IPOS.servicePct;
  }
  try {
    const data = await api('/api/menu');
    state.categories = data.categories;
    state.activeCat = state.categories[0]?.id ?? null;
    renderTabs();
    renderGrid();
    renderCart();
  } catch (err) {
    toast('菜單載入失敗：' + err.message);
  }
}

function tickClock() {
  const now = new Date();
  $('clock').textContent = now.toLocaleString('zh-HK', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
  });
}

// 事件只绑一次，别放进渲染函数里
document.querySelectorAll('.ch-btn').forEach((b) => {
  b.onclick = () => {
    state.channel = b.dataset.channel;
    document.querySelectorAll('.ch-btn').forEach((x) => x.classList.toggle('is-active', x === b));
    renderCart();
  };
});
$('clear-btn').onclick = clearCart;
$('submit-btn').onclick = submitOrder;
$('modal-close').onclick = () => { $('modal').hidden = true; };
$('modal-print').onclick = () => {
  if (state.lastOrderId) window.open(`/receipt/${state.lastOrderId}`, '_blank');
};

setInterval(tickClock, 1000);
tickClock();
loadMenu();
