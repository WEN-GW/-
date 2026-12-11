'use strict';

// 厨房屏用轮询：每 3 秒拉一次待处理/制作中/待取的订单
const POLL_MS = 3000;
const $ = (id) => document.getElementById(id);

function fmtMoney(cents) {
  return `HK$${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, '0')}`;
}

/** "2026-11-30 09:32:39" -> 已经过去几分钟 */
function minutesAgo(str) {
  const t = new Date(str.replace(' ', 'T')).getTime();
  const diff = Math.floor((Date.now() - t) / 60000);
  return diff <= 0 ? '剛剛' : `${diff} 分鐘前`;
}

let toastTimer = null;
function toast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2200);
}

const CH_ZH = { dine_in: '堂食', takeaway: '外賣' };
const PAY_ZH = { cash: '現金', octopus: '八達通', credit_card: '信用卡' };
const NEXT = { pending: ['cooking', '開始製作'], cooking: ['ready', '出餐'], ready: ['done', '完成'] };

/** 会话过期时接口返回 401，回登录页重新登入 */
function redirectIfUnauthorized(res) {
  if (res.status !== 401) return false;
  window.location.href = '/login?next=' + encodeURIComponent(location.pathname + location.search);
  return true;
}

function makeTicket(order) {
  const card = document.createElement('article');
  card.className = 'ticket';
  card.dataset.status = order.status;

  const top = document.createElement('div');
  top.className = 'ticket-top';
  const token = document.createElement('div');
  token.className = 'ticket-token';
  token.textContent = order.token_no;

  const meta = document.createElement('div');
  meta.className = 'ticket-meta';
  const tag = document.createElement('span');
  tag.className = 'tag' + (order.channel === 'takeaway' ? ' takeaway' : '');
  tag.textContent = CH_ZH[order.channel] || order.channel;
  meta.appendChild(tag);
  meta.append(
    document.createElement('br'),
    `${order.order_no}`,
    document.createElement('br'),
    `${minutesAgo(order.created_at)} · ${PAY_ZH[order.payment_method] || ''}`,
  );
  top.append(token, meta);

  const ul = document.createElement('ul');
  order.items.forEach((it) => {
    const li = document.createElement('li');
    const n = document.createElement('span');
    n.textContent = it.name_snapshot;
    const q = document.createElement('b');
    q.textContent = `×${it.qty}`;
    li.append(n, q);
    ul.appendChild(li);
  });

  card.append(top, ul);

  if (order.note) {
    const note = document.createElement('div');
    note.className = 'note';
    note.textContent = '備註：' + order.note;
    card.appendChild(note);
  }

  const actions = document.createElement('div');
  actions.className = 'actions';

  const next = NEXT[order.status];
  if (next) {
    const [nextStatus, label] = next;
    const go = document.createElement('button');
    go.className = 'btn primary small';
    go.type = 'button';
    go.textContent = label;
    go.onclick = () => setStatus(order.id, nextStatus);
    actions.appendChild(go);

    const cancel = document.createElement('button');
    cancel.className = 'btn ghost small';
    cancel.type = 'button';
    cancel.textContent = '取消';
    cancel.style.marginLeft = '8px';
    cancel.onclick = () => {
      if (confirm(`確定取消 ${order.token_no} 這張單？`)) setStatus(order.id, 'cancelled');
    };
    actions.appendChild(cancel);
  } else {
    const total = document.createElement('span');
    total.className = 'line-sub';
    total.textContent = `應收 ${fmtMoney(order.total_cents)}`;
    actions.appendChild(total);
  }

  card.appendChild(actions);
  return card;
}

async function setStatus(orderId, status) {
  try {
    const res = await fetch(`/api/orders/${orderId}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    });
    if (redirectIfUnauthorized(res)) return;
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data?.error?.message || `操作失敗 (${res.status})`);
    await refresh();
  } catch (err) {
    toast(err.message);
  }
}

async function refresh() {
  try {
    const res = await fetch('/api/orders?status=pending,cooking,ready&limit=100');
    if (redirectIfUnauthorized(res)) return;
    if (!res.ok) throw new Error(`載入失敗 (${res.status})`);
    const { orders } = await res.json();

    const buckets = { pending: [], cooking: [], ready: [] };
    orders.forEach((o) => buckets[o.status]?.push(o));

    Object.entries(buckets).forEach(([status, list]) => {
      const box = $(`col-${status}`);
      box.innerHTML = '';
      $(`count-${status}`).textContent = list.length;
      // 先下的单排在前面
      list.slice().reverse().forEach((o) => box.appendChild(makeTicket(o)));
    });
  } catch (err) {
    toast(err.message);
  }
}

function tickClock() {
  $('clock').textContent = new Date().toLocaleString('zh-HK', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  });
}

tickClock();
setInterval(tickClock, 1000);
refresh();
setInterval(refresh, POLL_MS);
