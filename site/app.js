(() => {
  const PAGE_SIZE = 60;
  let db = null;
  let stats = null;
  let activeNs = 'ALL';
  let activeConf = 'ALL';
  let query = '';
  let filtered = [];
  let shown = 0;

  const $ = (id) => document.getElementById(id);

  function esc(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function confGroup(c) {
    if (c === 'verified-deny') return 'verified';
    if (c.startsWith('verified-')) return 'verified';
    if (c === 'corroborated') return 'corroborated';
    if (c.startsWith('inferred-')) return 'inferred';
    if (c.startsWith('guide')) return 'guide';
    return 'unnamed';
  }

  function badgeClass(c) {
    if (c === 'verified-deny') return 'badge-deny';
    const g = confGroup(c);
    return `badge-${g}`;
  }

  function cppSig(e) {
    const params = e.p.map((p) => `${p.type} ${p.name}`).join(', ');
    return `${e.r} ${e.n}(${params})`;
  }

  function luaCall(e) {
    const params = e.p.map((p) => p.name).join(', ');
    return `${e.ns}.${e.n}(${params})`;
  }

  async function copyText(text, btn) {
    try {
      await navigator.clipboard.writeText(text);
      const prev = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = prev; }, 900);
    } catch {
      btn.textContent = 'Error';
    }
  }

  function renderStats() {
    const m = db.meta;
    const pctNamed = ((m.named / m.total) * 100).toFixed(1);
    $('meta-line').textContent = `${m.build_info.platform} ${m.build_info.version} · PE ${m.build_info.pe_timestamp}`;
    $('stats-bar').innerHTML = [
      ['Total Natives', m.total.toLocaleString()],
      ['Named', `${m.named.toLocaleString()} (${pctNamed}%)`],
      ['Verified In-Game', m.verified.toLocaleString()],
      ['Corroborated', (m.confidence.corroborated || 0).toLocaleString()],
      ['Namespaces', db.namespaces.length.toLocaleString()],
      ['Documented', m.documented.toLocaleString()],
    ].map(([label, val]) => `
      <div class="stat-card">
        <div class="stat-val">${esc(val)}</div>
        <div class="stat-label">${esc(label)}</div>
      </div>
    `).join('');
  }

  function renderFilters() {
    const pills = [
      ['ALL', 'All'],
      ['verified', 'Verified'],
      ['corroborated', 'Corroborated'],
      ['inferred', 'Inferred'],
      ['guide', 'Guide'],
      ['unnamed', 'Unnamed'],
    ];
    $('conf-filters').innerHTML = pills.map(([k, label]) =>
      `<button type="button" class="pill${activeConf === k ? ' active' : ''}" data-conf="${k}">${label}</button>`
    ).join('');
    $('conf-filters').querySelectorAll('button').forEach((btn) => {
      btn.addEventListener('click', () => {
        activeConf = btn.dataset.conf;
        renderFilters();
        applyFilter();
      });
    });

    const nsRows = [
      `<li class="ns-item${activeNs === 'ALL' ? ' active' : ''}" data-ns="ALL"><span>ALL</span><span class="ns-count">${db.meta.total}</span></li>`,
      ...stats.namespaces.map((row) =>
        `<li class="ns-item${activeNs === row.namespace ? ' active' : ''}" data-ns="${esc(row.namespace)}">
          <span>${esc(row.namespace)}</span>
          <span class="ns-count">${row.verified ? `✓${row.verified} · ` : ''}${row.total}</span>
        </li>`
      ),
    ];
    $('ns-list').innerHTML = nsRows.join('');
    $('ns-list').querySelectorAll('li').forEach((li) => {
      li.addEventListener('click', () => {
        activeNs = li.dataset.ns;
        renderFilters();
        applyFilter();
      });
    });
  }

  function cardEl(e) {
    const bKey = Object.keys(e.b)[0] || '';
    const rva = bKey ? e.b[bKey].rva : '—';
    const sig = cppSig(e);
    const el = document.createElement('article');
    el.className = 'native-card';
    el.innerHTML = `
      <div class="native-head">
        <div class="native-title">
          <span class="ns-tag">${esc(e.ns)}::</span>
          <strong>${esc(e.n)}</strong>
          <span class="badge ${badgeClass(e.c)}">${esc(e.c)}</span>
        </div>
        <div class="actions">
          <button type="button" class="btn" data-copy="hash">Hash</button>
          <button type="button" class="btn" data-copy="cpp">C++</button>
          <button type="button" class="btn" data-copy="lua">Lua</button>
        </div>
      </div>
      <div class="sig-box">${esc(sig)}</div>
      <div class="meta-row">
        <span>hash: ${esc(e.h)}</span>
        <span>rva (${esc(bKey)}): ${esc(rva)}</span>
        <span>vm cells: ${e.ac ?? '?'} → ${e.rc ?? 0}</span>
      </div>
      ${e.d ? `<p class="desc">${esc(e.d)}</p>` : `<p class="desc desc-empty">No behavioral description yet — only metadata imported from ${esc(e.s)}.</p>`}
      ${e.no ? `<p class="note">${esc(e.no)}</p>` : ''}
      ${e.p.length ? `
        <table class="params-table">
          <thead><tr><th>Param</th><th>Type</th><th>Description</th></tr></thead>
          <tbody>
            ${e.p.map((p) => `<tr><td>${esc(p.name)}</td><td>${esc(p.type)}</td><td>${esc(p.description || '—')}</td></tr>`).join('')}
          </tbody>
        </table>
      ` : ''}
      ${e.ex.length ? e.ex.map((ex) => `<pre class="sig-box">${esc(ex.code)}</pre>`).join('') : ''}
    `;
    el.querySelector('[data-copy="hash"]').addEventListener('click', (ev) => copyText(e.h, ev.target));
    el.querySelector('[data-copy="cpp"]').addEventListener('click', (ev) => copyText(sig, ev.target));
    el.querySelector('[data-copy="lua"]').addEventListener('click', (ev) => copyText(luaCall(e), ev.target));
    return el;
  }

  function renderMore() {
    const list = $('native-list');
    const slice = filtered.slice(shown, shown + PAGE_SIZE);
    const frag = document.createDocumentFragment();
    for (const e of slice) frag.appendChild(cardEl(e));
    list.appendChild(frag);
    shown += slice.length;
    $('load-more').classList.toggle('hidden', shown >= filtered.length);
  }

  function applyFilter() {
    const q = query.trim().toLowerCase();
    filtered = db.natives.filter((e) => {
      if (activeNs !== 'ALL' && e.ns !== activeNs) return false;
      if (activeConf !== 'ALL' && confGroup(e.c) !== activeConf) return false;
      if (!q) return true;
      const rva = Object.values(e.b).map((b) => b.rva.toLowerCase()).join(' ');
      return (
        e.n.toLowerCase().includes(q) ||
        e.h.toLowerCase().includes(q) ||
        e.ns.toLowerCase().includes(q) ||
        e.d.toLowerCase().includes(q) ||
        rva.includes(q)
      );
    });
    shown = 0;
    $('native-list').innerHTML = '';
    $('result-count').textContent = `${filtered.length.toLocaleString()} shown`;
    renderMore();
  }

  async function init() {
    try {
      const [dbRes, statsRes] = await Promise.all([
        fetch('data/natives.json'),
        fetch('data/stats.json'),
      ]);
      db = await dbRes.json();
      stats = await statsRes.json();
      renderStats();
      renderFilters();
      applyFilter();
    } catch (err) {
      $('meta-line').textContent = `Failed to load data: ${err}`;
    }
  }

  let debounce = null;
  $('search').addEventListener('input', (ev) => {
    clearTimeout(debounce);
    query = ev.target.value;
    debounce = setTimeout(applyFilter, 120);
  });
  $('load-more').addEventListener('click', renderMore);
  document.addEventListener('keydown', (ev) => {
    if (ev.key === '/' && document.activeElement !== $('search')) {
      ev.preventDefault();
      $('search').focus();
    }
  });

  init();
})();
