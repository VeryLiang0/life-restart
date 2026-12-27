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
    const firstInput = modal.querySelector(panelId + ' input[name="username"]');
    if (firstInput) firstInput.focus();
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
    function syncPoints() {
      const used = inputs.reduce(function (sum, el) {
        const v = Math.max(0, Math.min(10, parseInt(el.value, 10) || 0));
        return sum + v;
      }, 0);
      const remain = total - used;
      if (remainEl) remainEl.textContent = remain;
      if (submitBtn) submitBtn.disabled = remain !== 0;
      return remain;
    }
    checks.forEach(function (c) {
      c.addEventListener('change', function () {
        if (checks.filter(function (x) { return x.checked; }).length > 3) {
          c.checked = false;
          alert('最多只能选择 3 项天赋。');
        }
        syncTalents();
      });
    });
    inputs.forEach(function (el) {
      el.addEventListener('input', syncPoints);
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
    const count = Math.min(64, Math.max(32, Math.floor(window.innerWidth / 24)));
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

  // 防止网络慢时连点「推进一年 / 快进」导致连跳多步或重复结算
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (!form || !form.hasAttribute('data-submit-once')) return;
    if (form.dataset.submitting === '1') {
      e.preventDefault();
      e.stopPropagation();
      toast('正在推进中，请稍候…');
      return;
    }
    form.dataset.submitting = '1';
    setTimeout(function () { form.dataset.submitting = '0'; }, 3500);
  }, true);

  window.addEventListener('pageshow', function () {
    document.querySelectorAll('form[data-submitting="1"]').forEach(function (f) {
      f.dataset.submitting = '0';
    });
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
