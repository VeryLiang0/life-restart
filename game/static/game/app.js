/* 登录弹窗与开局属性分配交互 */
(function () {
  const modal = document.getElementById('login-modal');
  const openBtns = document.querySelectorAll('[data-open-login]');
  const closeBtns = document.querySelectorAll('[data-close-login]');
  const tabs = document.querySelectorAll('.tab-btn');

  function switchTab(target) {
    tabs.forEach(function (t) { t.classList.toggle('active', t.dataset.tab === target); });
    const loginPanel = document.getElementById('tab-login');
    const regPanel = document.getElementById('tab-register');
    if (loginPanel) loginPanel.classList.toggle('hidden', target !== 'login');
    if (regPanel) regPanel.classList.toggle('hidden', target !== 'register');
  }

  function openModal(next, targetTab) {
    if (!modal) return;
    if (next) {
      const nextInputs = modal.querySelectorAll('input[name="next"]');
      nextInputs.forEach(function (el) { el.value = next; });
    }
    if (targetTab === 'login' || targetTab === 'register') switchTab(targetTab);
    modal.classList.add('is-open');
    modal.setAttribute('aria-hidden', 'false');
    const panelId = targetTab === 'register' ? '#tab-register' : '#tab-login';
    const finePointer = !window.matchMedia || window.matchMedia('(pointer: fine)').matches;
    const firstInput = modal.querySelector(panelId + ' input[name="username"]');
    if (firstInput && finePointer) firstInput.focus();
  }

  function closeModal() {
    if (!modal) return;
    modal.classList.remove('is-open');
    modal.setAttribute('aria-hidden', 'true');
  }

  openBtns.forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.preventDefault();
      openModal(
        btn.dataset.next || (window.location.pathname + window.location.search),
        btn.dataset.tabTarget || 'login'
      );
    });
  });
  closeBtns.forEach(function (btn) { btn.addEventListener('click', closeModal); });
  if (modal) {
    modal.addEventListener('click', function (e) { if (e.target === modal) closeModal(); });
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeModal();
  });

  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () { switchTab(tab.dataset.tab); });
  });

  // 开局页：天赋限选 3 项 + 属性点实时统计
  const startForm = document.getElementById('start-form');
  if (startForm) {
    const total = window.START_TOTAL_POINTS || 20;
    const checks = Array.from(startForm.querySelectorAll('.talent-check'));
    const counter = document.getElementById('talent-count');
    const inputs = Array.from(startForm.querySelectorAll('.attr-input'));
    const remainEl = document.getElementById('remaining-points');
    const submitBtn = document.getElementById('submit-start');

    function syncTalents() {
      checks.forEach(function (c) {
        c.closest('.talent-card').classList.toggle('selected', c.checked);
      });
      if (counter) counter.textContent = checks.filter(function (c) { return c.checked; }).length;
    }
    function notify(msg) {
      if (window.lrToast) window.lrToast(msg); else alert(msg);
    }
    function syncPoints() {
      const used = inputs.reduce(function (sum, el) {
        const v = Math.max(0, Math.min(10, parseInt(el.value, 10) || 0));
        return sum + v;
      }, 0);
      const remain = total - used;
      if (remainEl) remainEl.textContent = remain;
      if (submitBtn) submitBtn.disabled = remain !== 0;
      inputs.forEach(function (el) {
        const box = el.closest('.attr-stepper');
        if (!box) return;
        const val = parseInt(el.value, 10) || 0;
        const minus = box.querySelector('[data-step="-1"]');
        if (minus) minus.classList.toggle('is-disabled', val <= 0);
      });
      return remain;
    }
    function setInputVal(el, val) {
      el.value = Math.max(0, Math.min(10, val));
      syncPoints();
    }
    checks.forEach(function (c) {
      c.addEventListener('change', function () {
        if (checks.filter(function (x) { return x.checked; }).length > 3) {
          c.checked = false;
          notify('最多选择 3 项天赋，先取消一项再选吧');
        }
        syncTalents();
      });
    });
    inputs.forEach(function (el) {
      el.addEventListener('input', syncPoints);
      el.addEventListener('change', function () {
        let v = parseInt(el.value, 10);
        if (isNaN(v)) v = 0;
        v = Math.max(0, Math.min(10, v));
        const others = inputs.filter(function (x) { return x !== el; })
          .reduce(function (s, x) { return s + (parseInt(x.value, 10) || 0); }, 0);
        if (others + v > total) v = Math.max(0, total - others);
        el.value = v;
        syncPoints();
      });
    });
    startForm.querySelectorAll('[data-step]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const step = parseInt(btn.dataset.step, 10) || 0;
        const input = btn.parentElement.querySelector('.attr-input');
        if (!input) return;
        const cur = parseInt(input.value, 10) || 0;
        if (step > 0 && cur >= 10) { notify('单项属性最多 10 点'); return; }
        if (step > 0 && syncPoints() <= 0) { notify('20 点已经分完啦，先减少其他属性再加点'); return; }
        setInputVal(input, cur + step);
      });
    });
    const evenBtn = document.getElementById('attr-even');
    if (evenBtn) evenBtn.addEventListener('click', function () {
      const n = inputs.length || 1;
      const base = Math.floor(total / n);
      let rem = total - base * n;
      inputs.forEach(function (el, i) {
        const extra = i < rem ? 1 : 0;
        el.value = Math.min(10, base + extra);
      });
      syncPoints();
    });
    const randBtn = document.getElementById('attr-random');
    if (randBtn) randBtn.addEventListener('click', function () {
      for (let attempt = 0; attempt < 30; attempt++) {
        const vals = inputs.map(function () { return 0; });
        for (let p = 0; p < total; p++) {
          const cand = inputs.map(function (_, i) { return i; }).filter(function (i) { return vals[i] < 10; });
          if (!cand.length) break;
          vals[cand[Math.floor(Math.random() * cand.length)]]++;
        }
        if (vals.reduce(function (a, b) { return a + b; }, 0) === total) {
          inputs.forEach(function (el, i) { el.value = vals[i]; });
          syncPoints();
          return;
        }
      }
    });
    const resetBtn = document.getElementById('attr-reset');
    const initialVals = inputs.map(function (el) { return el.value; });
    if (resetBtn) resetBtn.addEventListener('click', function () {
      inputs.forEach(function (el, i) { el.value = initialVals[i]; });
      syncPoints();
    });
    const talentRandom = document.getElementById('talent-random');
    if (talentRandom) talentRandom.addEventListener('click', function () {
      const pool = checks.slice();
      for (let i = pool.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        const tmp = pool[i]; pool[i] = pool[j]; pool[j] = tmp;
      }
      const picked = pool.slice(0, 3);
      checks.forEach(function (c) { c.checked = picked.indexOf(c) !== -1; });
      syncTalents();
    });
    const talentClear = document.getElementById('talent-clear');
    if (talentClear) talentClear.addEventListener('click', function () {
      checks.forEach(function (c) { c.checked = false; });
      syncTalents();
    });
    syncTalents();
    syncPoints();
  }
})();

/* 个性化外观系统：主题皮肤 / 强调色 / 动效 / 专属铭牌（纯本地存储，游客同样可用） */
(function () {
  const STORAGE_KEY = 'lr_ui_v1';
  const DEFAULTS = {
    theme: 'starlight', accent: '', fx: 'particles', radius: 'soft',
    grid: 'on', hover: 'on', avatar: '✦', nick: '', motto: ''
  };
  const THEMES = ['starlight', 'sakura', 'forest', 'cyber', 'sunset', 'ink'];
  const THEME_MOTTOS = {
    starlight: '人生如逆旅，我亦是行人。',
    sakura: '把日子调成樱花味的，慢慢开花。',
    forest: '像树一样生长，安静而有力量。',
    cyber: '在数据的洪流里，写下自己的规则。',
    sunset: '把每个黄昏，都过成新的开始。',
    ink: '落笔无悔，人生自在。'
  };

  let state = Object.assign({}, DEFAULTS);
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    Object.assign(state, saved);
  } catch (e) {}
  if (!THEMES.includes(state.theme)) state.theme = 'starlight';
  try {
    const urlTheme = new URLSearchParams(window.location.search).get('theme');
    if (urlTheme && THEMES.includes(urlTheme)) state.theme = urlTheme;
  } catch (e) {}

  function save() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) {}
  }

  function hexToRgba(hex, alpha) {
    const m = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex || '');
    if (!m) return '';
    return `rgba(${parseInt(m[1], 16)}, ${parseInt(m[2], 16)}, ${parseInt(m[3], 16)}, ${alpha})`;
  }

  function currentMotto() {
    return state.motto.trim() || THEME_MOTTOS[state.theme] || THEME_MOTTOS.starlight;
  }

  function applyAll() {
    const root = document.documentElement;
    root.setAttribute('data-theme', state.theme);
    root.setAttribute('data-fx', state.fx);
    root.setAttribute('data-radius', state.radius);
    root.setAttribute('data-grid', state.grid);
    root.setAttribute('data-hover', state.hover);
    if (state.accent) {
      root.style.setProperty('--accent', state.accent);
      root.style.setProperty('--accent-soft', hexToRgba(state.accent, 0.14));
    } else {
      root.style.removeProperty('--accent');
      root.style.removeProperty('--accent-soft');
    }

    // 同步移动端浏览器顶栏颜色（亮色皮肤用浅色顶栏，不再一片漆黑）
    try {
      const bg = getComputedStyle(root).getPropertyValue('--bg').trim();
      const metaTheme = document.querySelector('meta[name="theme-color"]');
      if (bg && metaTheme) metaTheme.setAttribute('content', bg);
    } catch (e) {}

    // 铭牌与导航徽章
    const nameText = state.nick.trim() || '旅人';
    document.querySelectorAll('.js-motto-avatar').forEach(el => { el.textContent = state.avatar || '✦'; });
    document.querySelectorAll('.js-motto-name').forEach(el => { el.textContent = nameText; });
    document.querySelectorAll('.js-motto-text').forEach(el => { el.textContent = currentMotto(); });
    const chipAvatar = document.getElementById('chip-avatar');
    if (chipAvatar) chipAvatar.textContent = state.avatar || '✦';
    const guestName = document.getElementById('chip-guest-name');
    if (guestName) guestName.textContent = state.nick.trim() ? state.nick.trim() : '游客模式';

    syncControls();
  }

  function syncControls() {
    document.querySelectorAll('[data-theme-card]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.themeCard === state.theme);
    });
    document.querySelectorAll('[data-set-theme]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.setTheme === state.theme);
    });
    document.querySelectorAll('[data-set-accent]').forEach(btn => {
      btn.classList.toggle('active', (btn.dataset.setAccent || '') === (state.accent || ''));
    });
    document.querySelectorAll('[data-seg]').forEach(group => {
      const key = group.dataset.seg;
      group.querySelectorAll('button').forEach(b => b.classList.toggle('active', b.dataset.value === state[key]));
    });
    document.querySelectorAll('[data-toggle]').forEach(input => {
      input.checked = state[input.dataset.toggle] === 'on';
    });
    document.querySelectorAll('#avatar-pick-row [data-avatar]').forEach(b => {
      b.classList.toggle('active', b.dataset.avatar === state.avatar);
    });
    const nickInput = document.getElementById('custom-nick');
    const mottoInput = document.getElementById('custom-motto');
    if (nickInput && document.activeElement !== nickInput) nickInput.value = state.nick;
    if (mottoInput && document.activeElement !== mottoInput) mottoInput.value = state.motto;
  }

  // 装扮弹窗开关
  const themeModal = document.getElementById('theme-modal');
  function openThemeModal() {
    if (!themeModal) return;
    themeModal.classList.add('is-open');
    themeModal.setAttribute('aria-hidden', 'false');
  }
  function closeThemeModal() {
    if (!themeModal) return;
    themeModal.classList.remove('is-open');
    themeModal.setAttribute('aria-hidden', 'true');
  }

  document.querySelectorAll('#open-theme-btn, [data-open-theme]').forEach(btn => {
    btn.addEventListener('click', function (e) { e.preventDefault(); openThemeModal(); });
  });
  document.querySelectorAll('[data-close-theme]').forEach(btn => btn.addEventListener('click', closeThemeModal));
  if (themeModal) {
    themeModal.addEventListener('click', function (e) { if (e.target === themeModal) closeThemeModal(); });
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && themeModal && themeModal.classList.contains('is-open')) closeThemeModal();
  });

  // 事件绑定
  document.addEventListener('click', function (e) {
    const themeBtn = e.target.closest('[data-theme-card], [data-set-theme]');
    if (themeBtn) {
      state.theme = themeBtn.dataset.themeCard || themeBtn.dataset.setTheme;
      save(); applyAll(); restartParticles();
      return;
    }
    const accentBtn = e.target.closest('[data-set-accent]');
    if (accentBtn) {
      state.accent = accentBtn.dataset.setAccent || '';
      save(); applyAll();
    }
  });
  document.querySelectorAll('[data-seg]').forEach(group => {
    const key = group.dataset.seg;
    group.querySelectorAll('button').forEach(b => {
      b.addEventListener('click', function () {
        state[key] = b.dataset.value;
        save(); applyAll();
        if (key === 'fx') restartParticles();
      });
    });
  });
  document.querySelectorAll('[data-toggle]').forEach(input => {
    input.addEventListener('change', function () {
      state[input.dataset.toggle] = input.checked ? 'on' : 'off';
      save(); applyAll();
    });
  });
  document.querySelectorAll('#avatar-pick-row [data-avatar]').forEach(b => {
    b.addEventListener('click', function () {
      state.avatar = b.dataset.avatar; save(); applyAll();
    });
  });
  const nickInput = document.getElementById('custom-nick');
  const mottoInput = document.getElementById('custom-motto');
  if (nickInput) nickInput.addEventListener('input', function () { state.nick = nickInput.value; save(); applyAll(); });
  if (mottoInput) mottoInput.addEventListener('input', function () { state.motto = mottoInput.value; save(); applyAll(); });

  const resetBtn = document.getElementById('reset-theme-btn');
  if (resetBtn) {
    resetBtn.addEventListener('click', function () {
      state = Object.assign({}, DEFAULTS);
      save(); applyAll(); restartParticles();
    });
  }

  // 当前导航高亮
  const path = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(a => {
    const href = a.getAttribute('href') || '';
    if (!href.startsWith('/')) return;
    if (path === href || (href !== '/' && path.indexOf(href) === 0)) a.classList.add('is-active');
  });

  // 岔路键盘快捷选择（1~4 或 A~D）
  document.addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (document.querySelector('.modal-backdrop.is-open')) return;
    const tag = (document.activeElement && document.activeElement.tagName) || '';
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag)) return;
    const keyMap = { '1': 0, '2': 1, '3': 2, '4': 3, a: 0, b: 1, c: 2, d: 3 };
    const idx = keyMap[e.key.toLowerCase()];
    if (idx === undefined) return;
    const opts = document.querySelectorAll('.choice-options .choice-option');
    if (opts[idx]) { e.preventDefault(); opts[idx].click(); }
  });

  // 按钮与抉择卡片点击涟漪
  document.addEventListener('click', function (e) {
    const btn = e.target.closest('.btn, .choice-option');
    if (!btn) return;
    const rect = btn.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const span = document.createElement('span');
    span.className = 'ripple-ink';
    span.style.width = span.style.height = size + 'px';
    span.style.left = (e.clientX ? e.clientX - rect.left : rect.width / 2) + 'px';
    span.style.top = (e.clientY ? e.clientY - rect.top : rect.height / 2) + 'px';
    btn.appendChild(span);
    setTimeout(() => span.remove(), 600);
  });

  // 主题粒子画布（每套皮肤对应不同的粒子意象）
  const canvas = document.getElementById('fx-canvas');
  const ctx = canvas ? canvas.getContext('2d') : null;
  let particles = [];
  let rafId = null;
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function resizeCanvas() {
    if (!canvas) return;
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }

  function buildParticles() {
    if (!canvas) return;
    particles = [];
    const isSmallScreen = window.innerWidth < 640;
    const saveData = navigator.connection && navigator.connection.saveData;
    if (saveData) return;
    const count = isSmallScreen
      ? Math.min(26, Math.max(14, Math.floor(window.innerWidth / 15)))
      : Math.min(64, Math.max(32, Math.floor(window.innerWidth / 24)));
    for (let i = 0; i < count; i++) {
      particles.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        r: 1 + Math.random() * 2.6,
        speed: 0.25 + Math.random() * 0.7,
        sway: Math.random() * Math.PI * 2,
        alpha: 0.2 + Math.random() * 0.55,
        rot: Math.random() * Math.PI * 2
      });
    }
  }

  function drawParticle(p, theme, t) {
    ctx.save();
    ctx.globalAlpha = p.alpha;
    if (theme === 'sakura') {
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      ctx.fillStyle = '#ec6a95';
      ctx.beginPath();
      ctx.ellipse(0, 0, p.r * 2.2, p.r * 1.2, 0, 0, Math.PI * 2);
      ctx.fill();
    } else if (theme === 'cyber') {
      ctx.fillStyle = Math.random() > 0.5 ? '#00f0ff' : '#c45cff';
      ctx.fillRect(p.x, p.y, p.r * 1.1, p.r * 3.4);
    } else if (theme === 'ink') {
      ctx.fillStyle = '#3f6078';
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, p.r * 2.4, p.r * 1.3, p.rot, 0, Math.PI * 2);
      ctx.fill();
    } else if (theme === 'forest') {
      ctx.fillStyle = '#4fe0b3';
      ctx.shadowColor = '#4fe0b3';
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 0.85, 0, Math.PI * 2);
      ctx.fill();
    } else if (theme === 'sunset') {
      ctx.fillStyle = '#f07c3e';
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 0.9, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.fillStyle = p.r > 2.6 ? '#f2b866' : '#9fb0ff';
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 0.75, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  let lastTick = 0;
  function loop(ts) {
    if (state.fx !== 'particles' || document.hidden) {
      rafId = null;
      return;
    }
    rafId = requestAnimationFrame(loop);
    if (ts - lastTick < 33) return; // 约 30fps，省电流畅
    lastTick = ts;
    const theme = state.theme;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const t = ts * 0.001;
    particles.forEach(p => {
      p.sway += 0.015;
      if (theme === 'sakura') {
        p.y += p.speed * 0.75; p.x += Math.sin(p.sway) * 0.6 + 0.2; p.rot += 0.012;
      } else if (theme === 'cyber') {
        p.y += p.speed * 1.7;
      } else if (theme === 'ink') {
        p.y += p.speed * 0.18; p.x += 0.25 + Math.sin(p.sway) * 0.2;
      } else if (theme === 'forest' || theme === 'sunset') {
        p.y -= p.speed * 0.45; p.x += Math.sin(p.sway) * 0.35;
      } else {
        p.y -= p.speed * 0.2; p.x += Math.sin(p.sway) * 0.18;
        p.alpha = 0.18 + (Math.sin(t * 2 + p.sway * 5) + 1) * 0.26;
      }
      if (p.y < -10) { p.y = canvas.height + 10; p.x = Math.random() * canvas.width; }
      if (p.y > canvas.height + 10) { p.y = -10; p.x = Math.random() * canvas.width; }
      if (p.x < -10) p.x = canvas.width + 10;
      if (p.x > canvas.width + 10) p.x = -10;
      drawParticle(p, theme, t);
    });
  }

  function restartParticles() {
    if (!canvas || !ctx) return;
    if (rafId) { cancelAnimationFrame(rafId); rafId = null; }
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (state.fx === 'particles' && !reducedMotion) {
      resizeCanvas(); buildParticles();
      rafId = requestAnimationFrame(loop);
    }
  }
  window.addEventListener('resize', function () {
    if (state.fx === 'particles' && !rafId) restartParticles();
  });
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden && state.fx === 'particles' && !rafId) restartParticles();
  });

  // 结局页庆祝礼花（仅播放一次，约 2.8 秒）
  function launchConfetti() {
    const c = document.getElementById('confetti-canvas');
    if (!c || reducedMotion) return;
    const cctx = c.getContext('2d');
    c.width = window.innerWidth; c.height = window.innerHeight;
    const colors = ['#f2b866', '#7c8cff', '#ff6b9d', '#4fe0b3', '#a78bfa', '#38bdf8'];
    const pieces = Array.from({ length: 110 }, function () {
      return {
        x: c.width * (0.2 + Math.random() * 0.6), y: -20 - Math.random() * 140,
        w: 5 + Math.random() * 6, h: 4 + Math.random() * 5,
        vy: 2.2 + Math.random() * 3.4, vx: (Math.random() - 0.5) * 3.2,
        rot: Math.random() * 6, vr: (Math.random() - 0.5) * 0.22,
        color: colors[Math.floor(Math.random() * colors.length)]
      };
    });
    const start = performance.now();
    function frame(now) {
      const elapsed = now - start;
      cctx.clearRect(0, 0, c.width, c.height);
      if (elapsed > 2900) return;
      pieces.forEach(function (p) {
        p.y += p.vy; p.x += p.vx + Math.sin(p.y * 0.03) * 0.7; p.rot += p.vr;
        cctx.save(); cctx.translate(p.x, p.y); cctx.rotate(p.rot);
        cctx.globalAlpha = Math.max(0, 1 - elapsed / 2900);
        cctx.fillStyle = p.color; cctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
        cctx.restore();
      });
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  applyAll();
  restartParticles();
  if (document.body.classList.contains('result-page')) launchConfetti();
})();

/* ---------- 易用性优化：分享复制、防连点、桌面安装与轻提示 ---------- */
(function () {
  'use strict';

  function toast(msg) {
    var box = document.querySelector('.lr-toast');
    if (!box) {
      box = document.createElement('div');
      box.className = 'lr-toast';
      box.setAttribute('role', 'status');
      document.body.appendChild(box);
    }
    box.textContent = msg;
    box.classList.add('show');
    clearTimeout(box._timer);
    box._timer = setTimeout(function () { box.classList.remove('show'); }, 2600);
  }
  window.lrToast = toast;

  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(ta);
  }

  function copyText(text, okMsg) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () {
        toast(okMsg || '已复制');
      }).catch(function () {
        fallbackCopy(text); toast(okMsg || '已复制');
      });
    } else {
      fallbackCopy(text); toast(okMsg || '已复制');
    }
  }

  document.querySelectorAll('[data-copy-link]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      copyText(location.origin + '/', '网址已复制，直接发给朋友就能打开 ✦');
    });
  });

  document.querySelectorAll('[data-share-result]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var url = location.origin + '/';
      var text = '我在「人生重开模拟器」里替' + btn.dataset.nickname + '过完了一生：享年 ' +
        btn.dataset.age + ' 岁，结局「' + btn.dataset.ending + '」。你也来试试这一世会怎么活 →';
      if (navigator.share) {
        navigator.share({ title: '人生重开模拟器', text: text, url: url }).catch(function () {});
      } else {
        copyText(text + '\n' + url, '分享文案与链接已复制，粘贴发给朋友吧 ✦');
      }
    });
  });

  // 防止网络慢时连点「推进一年 / 快进」导致连跳多步或重复结算（同一提交地址的表单一起锁定）
  function releaseGroup(action) {
    document.querySelectorAll('form[data-submit-once]').forEach(function (f) {
      if (!action || f.getAttribute('action') === action) {
        f.dataset.submitting = '0';
        f.classList.remove('is-busy');
      }
    });
  }

  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (!form || !form.hasAttribute('data-submit-once')) return;
    var action = form.getAttribute('action') || '';
    if (form.dataset.submitting === '1') {
      e.preventDefault();
      e.stopPropagation();
      toast('正在推进中，请稍候…');
      return;
    }
    releaseGroup(action);
    form.dataset.submitting = '1';
    document.querySelectorAll('form[data-submit-once]').forEach(function (f) {
      if (f !== form && (f.getAttribute('action') || '') === action) {
        f.dataset.submitting = '1';
      }
    });
    form.classList.add('is-busy');
    document.querySelectorAll('form[data-submit-once]').forEach(function (f) {
      if ((f.getAttribute('action') || '') === action) f.classList.add('is-busy');
    });
    setTimeout(function () { releaseGroup(action); }, 3500);
  }, true);

  window.addEventListener('pageshow', function () {
    releaseGroup('');
  });

  // 支持 PWA 的浏览器出现安装横幅时给出「安装到桌面」入口
  var deferredPrompt = null;
  var installBtn = document.getElementById('install-app-btn');
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    deferredPrompt = e;
    if (installBtn) installBtn.hidden = false;
  });
  if (installBtn) {
    installBtn.addEventListener('click', function () {
      if (!deferredPrompt) return;
      deferredPrompt.prompt();
      deferredPrompt.userChoice.finally(function () {
        deferredPrompt = null; installBtn.hidden = true;
      });
    });
  }
})();

/* ---------- 多设备细节：弹窗锁背景滚动、导航定位、岔路直达、桌面空格推进 ---------- */
(function () {
  'use strict';

  // 1. 弹窗打开时锁定底层页面滚动（适配移动端底部抽屉）
  var backdrops = document.querySelectorAll('.modal-backdrop');
  function syncModalLock() {
    var anyOpen = !!document.querySelector('.modal-backdrop.is-open');
    document.body.classList.toggle('modal-open', anyOpen);
  }
  if (window.MutationObserver && backdrops.length) {
    var mo = new MutationObserver(syncModalLock);
    backdrops.forEach(function (b) { mo.observe(b, { attributes: true, attributeFilter: ['class'] }); });
    syncModalLock();
  }

  // 2. 手机横滑导航：把当前页面导航胶囊滚动到可视区域中间（只改横向 scrollLeft，不触发页面跳动）
  function centerActiveNav() {
    var nav = document.getElementById('main-nav');
    if (!nav) return;
    var active = nav.querySelector('a.is-active');
    if (!active || nav.scrollWidth <= nav.clientWidth) return;
    nav.scrollLeft = Math.max(0, active.offsetLeft - nav.clientWidth / 2 + active.offsetWidth / 2);
  }
  centerActiveNav();

  // 3. 手机进入岔路页面：自动定位到岔路卡片，不用越过整个属性面板去找选项
  var crossroad = document.getElementById('crossroad');
  if (crossroad && window.innerWidth <= 960) {
    var scrollToCrossroad = function () {
      var header = document.querySelector('.site-header');
      var offset = header ? header.offsetHeight + 10 : 100;
      var y = crossroad.getBoundingClientRect().top + window.pageYOffset - offset;
      window.scrollTo(0, Math.max(0, y));
    };
    setTimeout(scrollToCrossroad, 80);
    window.addEventListener('load', function () { setTimeout(scrollToCrossroad, 60); });
  }

  // 4. 桌面端空格键推进一年（输入框聚焦、弹窗打开、停留在岔路时不触发）
  document.addEventListener('keydown', function (e) {
    if (e.code !== 'Space' && e.key !== ' ') return;
    if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    if (document.querySelector('.modal-backdrop.is-open')) return;
    if (document.getElementById('crossroad')) return;
    var tag = (document.activeElement && document.activeElement.tagName) || '';
    if (['INPUT', 'TEXTAREA', 'SELECT', 'BUTTON', 'A'].indexOf(tag) !== -1) return;
    var form = document.querySelector('form[data-advance-one]');
    if (!form) return;
    e.preventDefault();
    if (form.requestSubmit) form.requestSubmit();
    else form.submit();
  });
})();

/* DeepSeek 自定义 API 配置：Key 仅存本机 localStorage 与 Cookie，不落业务数据库 */
(function () {
  var LS_KEY = 'lr_ds_cfg_v1';
  var CK_KEY = 'lr_ai_cfg';
  var STYLE_NAMES = {
    warm: '温柔传记', witty: '犀利吐槽', wuxia: '武侠评书', epic: '史记列传', cyber: '赛博档案'
  };

  function getCookie(name) {
    var parts = document.cookie ? document.cookie.split('; ') : [];
    for (var i = 0; i < parts.length; i++) {
      var kv = parts[i].split('=');
      if (kv[0] === name) return kv.slice(1).join('=');
    }
    return '';
  }

  function readSaved() {
    try {
      var raw = JSON.parse(localStorage.getItem(LS_KEY) || 'null');
      if (raw && raw.api_key) return raw;
    } catch (e) {}
    try {
      var ck = getCookie(CK_KEY);
      if (ck) {
        var obj = JSON.parse(decodeURIComponent(ck));
        if (obj && obj.api_key) return obj;
      }
    } catch (e) {}
    return null;
  }

  function writeSaved(cfg) {
    try { localStorage.setItem(LS_KEY, JSON.stringify(cfg)); } catch (e) {}
    var c = CK_KEY + '=' + encodeURIComponent(JSON.stringify(cfg)) + '; Max-Age=2592000; Path=/; SameSite=Lax';
    if (location.protocol === 'https:') c += '; Secure';
    document.cookie = c;
  }

  function clearSaved() {
    try { localStorage.removeItem(LS_KEY); } catch (e) {}
    document.cookie = CK_KEY + '=; Max-Age=0; Path=/; SameSite=Lax';
  }

  function csrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content && meta.content !== 'NOTPROVIDED') return meta.content;
    return decodeURIComponent(getCookie('csrftoken') || '');
  }

  function syncBadge() {
    var cfg = readSaved();
    var badge = document.getElementById('ds-status-badge');
    if (badge) {
      if (cfg) {
        badge.textContent = '已启用 DeepSeek · ' + cfg.model;
        badge.classList.add('is-active');
      } else {
        badge.textContent = '当前：本地文本引擎';
        badge.classList.remove('is-active');
      }
    }
    var hint = document.getElementById('ds-current-hint');
    if (hint) {
      if (cfg) {
        hint.textContent = '已在本机启用 DeepSeek（' + cfg.model + ' · ' + (STYLE_NAMES[cfg.style] || cfg.style) + '）。点下方「重新生成总结」即可用该配置重写，想换文风可回首页切换。';
      } else {
        hint.textContent = '当前使用本地引擎生成。回首页「DeepSeek 大模型对接」填入自己的 API Key，可解锁 5 种文风的大模型传记。';
      }
    }
    syncChips(cfg ? cfg.style : 'warm');
  }

  function syncChips(style) {
    document.querySelectorAll('[data-style-chip]').forEach(function (el) {
      el.classList.toggle('is-on', el.getAttribute('data-style-chip') === style);
    });
  }

  function feedback(msg, kind) {
    var el = document.getElementById('ds-feedback');
    if (!el) return;
    el.textContent = msg;
    el.classList.remove('is-ok', 'is-err');
    if (kind) el.classList.add(kind === 'ok' ? 'is-ok' : 'is-err');
  }

  var dsForm = document.getElementById('ds-config-form');
  if (dsForm) {
    var keyInput = document.getElementById('ds-api-key');
    var modelSel = document.getElementById('ds-model');
    var styleSel = document.getElementById('ds-style');
    var saved = readSaved();
    if (saved) {
      keyInput.value = saved.api_key || '';
      modelSel.value = saved.model || 'deepseek-chat';
      styleSel.value = saved.style || 'warm';
    }

    document.getElementById('ds-toggle-key').addEventListener('click', function () {
      var show = keyInput.type === 'password';
      keyInput.type = show ? 'text' : 'password';
      this.textContent = show ? '隐藏' : '显示';
    });

    styleSel.addEventListener('change', function () { syncChips(styleSel.value); });
    document.querySelectorAll('[data-style-chip]').forEach(function (chip) {
      chip.addEventListener('click', function () {
        styleSel.value = chip.getAttribute('data-style-chip');
        syncChips(styleSel.value);
      });
    });

    dsForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var key = keyInput.value.trim();
      if (key.length < 10 || /\s/.test(key)) {
        feedback('请先填写有效的 DeepSeek API Key（形如 sk- 开头的一串字符）。', 'err');
        keyInput.focus();
        return;
      }
      var cfg = { api_key: key, model: modelSel.value, style: styleSel.value };
      writeSaved(cfg);
      syncBadge();
      feedback('已保存并启用 DeepSeek（' + cfg.model + ' · ' + STYLE_NAMES[cfg.style] + '）。正常开局推进，落幕时会自动生成大模型传记。', 'ok');
      if (window.lrToast) window.lrToast('DeepSeek 已启用');
    });

    document.getElementById('ds-test-btn').addEventListener('click', function () {
      var btn = this;
      var key = keyInput.value.trim();
      if (key.length < 10) {
        feedback('请先填入 API Key 再测试连接。', 'err');
        keyInput.focus();
        return;
      }
      btn.disabled = true;
      btn.textContent = '连接中…';
      feedback('正在请求 DeepSeek 官方接口验证 Key（最长约 25 秒）…');
      var ctrl = new AbortController();
      var timer = setTimeout(function () { ctrl.abort(); }, 28000);
      fetch('/ai/deepseek/test/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
        credentials: 'same-origin',
        body: JSON.stringify({ api_key: key, model: modelSel.value }),
        signal: ctrl.signal
      }).then(function (r) { return r.json(); }).then(function (data) {
        clearTimeout(timer);
        if (data.ok) {
          feedback('连接成功！DeepSeek 模型回复：「' + data.reply + '」。现在可以点「保存并启用」了。', 'ok');
        } else {
          feedback('连接失败：' + (data.error || '未知错误'), 'err');
        }
      }).catch(function (err) {
        clearTimeout(timer);
        feedback(err && err.name === 'AbortError' ? '请求超时，请检查网络后重试。' : '请求异常：' + err, 'err');
      }).finally(function () {
        btn.disabled = false;
        btn.textContent = '测试连接';
      });
    });

    document.getElementById('ds-clear-btn').addEventListener('click', function () {
      clearSaved();
      keyInput.value = '';
      syncBadge();
      feedback('已清除本机保存的 DeepSeek 配置，后续将使用本地总结引擎。');
      if (window.lrToast) window.lrToast('已恢复本地总结引擎');
    });
  }

  // 结局页「重新生成总结」自动携带本机配置的 DeepSeek Key 与文风
  var regenForm = document.getElementById('regenerate-form');
  if (regenForm) {
    regenForm.addEventListener('submit', function () {
      var cfg = readSaved();
      if (!cfg || !cfg.api_key) return;
      [['ai_api_key', cfg.api_key], ['ai_model', cfg.model || 'deepseek-chat'], ['ai_style', cfg.style || 'warm']].forEach(function (pair) {
        var input = regenForm.querySelector('input[name="' + pair[0] + '"]');
        if (!input) {
          input = document.createElement('input');
          input.type = 'hidden';
          input.name = pair[0];
          regenForm.appendChild(input);
        }
        input.value = pair[1];
      });
    });
  }

  syncBadge();
})();
