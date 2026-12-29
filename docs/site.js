'use strict';

const root = document.documentElement;
const zh = root.lang === 'zh-Hans';
const mast = document.querySelector('.mast');
const menu = document.querySelector('.menu');
const nav = document.querySelector('nav');
const mobile = matchMedia('(max-width: 760px)');
root.classList.add('js');

function setMenu(open) {
  mast.classList.toggle('open', open);
  menu.setAttribute('aria-expanded', String(open));
  menu.setAttribute('aria-label', open
    ? (zh ? '关闭导航' : 'Close navigation')
    : (zh ? '打开导航' : 'Open navigation'));
}
menu.addEventListener('click', () => {
  const open = !mast.classList.contains('open');
  setMenu(open);
});
mast.addEventListener('keydown', event => {
  if (event.key === 'Escape' && mast.classList.contains('open')) {
    setMenu(false);
    menu.focus();
  }
});
document.addEventListener('click', event => {
  if (mast.classList.contains('open') && !menu.contains(event.target)) setMenu(false);
});
document.addEventListener('focusin', event => {
  if (!nav.contains(event.target) && !menu.contains(event.target)) setMenu(false);
});
mobile.addEventListener('change', () => setMenu(false));

const commands = document.querySelector('#commands');
if (commands) {
  const note = document.querySelector('#method-note');
  const methods = {
    pip: [commands.textContent, note.textContent],
    npx: [
      'npx stata-cli detect\nnpx stata-cli run "display 1+1"',
      zh ? '需要 Node.js。npm 包会调用 uvx、pipx 或已安装 stata-cli 的 Python 环境。' : 'Requires Node.js. The npm wrapper uses uvx, pipx or a Python environment with stata-cli installed.'
    ],
    source: [
      `git clone https://github.com/ashuiGordon/stata-cli.git
cd stata-cli
python -m pip install -e '.[data]'
stata-cli detect
stata-cli run "display 1+1"`,
      zh ? '使用可编辑安装，直接运行本地仓库中的代码。' : 'Use this editable install to run the CLI from your local checkout.'
    ]
  };
  const methodButtons = document.querySelectorAll('[data-method]');
  methodButtons.forEach(button => button.addEventListener('click', () => {
    methodButtons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    [commands.textContent, note.textContent] = methods[button.dataset.method];
    document.querySelector('[data-copy="commands"]').classList.remove('copied');
  }));
}

function example() {
  const requests = Array.from(document.querySelectorAll('.request'), el => el.textContent);
  return [document.querySelector('#stream-command').textContent + " <<'JSONL'", ...requests, 'JSONL'].join('\n');
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const focus = document.activeElement;
    const field = document.createElement('textarea');
    field.value = text;
    field.style.cssText = 'position:fixed;top:0;left:-9999px';
    document.body.append(field);
    field.select();
    try {
      return document.execCommand('copy');
    } catch {
      return false;
    } finally {
      field.remove();
      focus?.focus({preventScroll: true});
    }
  }
}

const notice = document.querySelector('#notice');
let feedbackTimer;
document.querySelectorAll('[data-copy]').forEach(button => {
  button.addEventListener('click', async () => {
    const id = button.dataset.copy;
    const text = id === 'workflow' ? example() : document.getElementById(id).textContent;
    if (!await copy(text)) {
      window.prompt(zh ? '选择并复制命令' : 'Select and copy the command', text);
      return;
    }
    clearTimeout(feedbackTimer);
    document.querySelector('.copied')?.classList.remove('copied');
    button.classList.add('copied');
    notice.textContent = zh ? '已复制到剪贴板' : 'Copied to clipboard';
    notice.classList.add('visible');
    feedbackTimer = setTimeout(() => {
      button.classList.remove('copied');
      notice.classList.remove('visible');
      notice.textContent = '';
    }, 1800);
  });
});

const motion = matchMedia('(prefers-reduced-motion: no-preference)');
const keycap = document.querySelector('.hero-art img');
const photo = document.querySelector('.research-photo img');
if (keycap && photo) {
  const navLinks = Array.from(nav.querySelectorAll('a[href^="#"]'));
  const sections = navLinks.map(link => document.querySelector(link.hash));
  let scrollFrame;
  function renderScroll() {
    scrollFrame = null;
    const height = window.innerHeight;
    const current = sections.reduce((last, section, index) =>
      section.getBoundingClientRect().top <= height * .3 ? index : last, 0);
    if (!navLinks[current].hasAttribute('aria-current')) {
      nav.querySelector('[aria-current]')?.removeAttribute('aria-current');
      navLinks[current].setAttribute('aria-current', 'location');
    }
    if (!motion.matches) return;

    if (!mobile.matches && window.scrollY < height + keycap.clientHeight) {
      const progress = Math.min(1, Math.max(0, window.scrollY / height));
      keycap.style.setProperty('--offset', progress * 5 + '%');
      keycap.style.setProperty('--turn', progress * 4 + 'deg');
    }
    const rect = photo.parentElement.getBoundingClientRect();
    if (rect.top < height && rect.bottom > 0) {
      const progress = (height - rect.top) / (height + rect.height);
      photo.style.setProperty('--offset', (progress - .5) * 8 + '%');
    }
  }
  function requestScrollFrame() {
    if (!scrollFrame) scrollFrame = requestAnimationFrame(renderScroll);
  }
  function resetMotion() {
    keycap.style.removeProperty('--offset');
    keycap.style.removeProperty('--turn');
    photo.style.removeProperty('--offset');
    requestScrollFrame();
  }
  window.addEventListener('scroll', requestScrollFrame, {passive: true});
  window.addEventListener('resize', requestScrollFrame);
  window.addEventListener('load', requestScrollFrame);
  motion.addEventListener('change', resetMotion);
  mobile.addEventListener('change', resetMotion);
  requestScrollFrame();
}

if ('IntersectionObserver' in window && motion.matches) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.replace('pending', 'revealed');
      observer.unobserve(entry.target);
    }
  }, {rootMargin: '0px 0px -3% 0px'});
  document.querySelectorAll('[data-reveal]').forEach(el => {
    el.classList.add('pending');
    observer.observe(el);
  });
}

// The small trailing dot complements the native cursor and stops at rest.
const pointer = document.querySelector('.pointer');
const fine = matchMedia('(hover: hover) and (pointer: fine)');
let x, y, targetX, targetY, pointerFrame;
function follow() {
  x += (targetX - x) * .23;
  y += (targetY - y) * .23;
  pointer.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0)';
  const distance = Math.hypot(targetX - x, targetY - y);
  pointerFrame = distance > .3 ? requestAnimationFrame(follow) : null;
}
function hidePointer() {
  pointer.classList.remove('active');
  cancelAnimationFrame(pointerFrame);
  pointerFrame = x = y = null;
}
window.addEventListener('pointermove', event => {
  if (!motion.matches || !fine.matches || event.pointerType !== 'mouse') return;
  targetX = event.clientX;
  targetY = event.clientY;
  x ??= targetX;
  y ??= targetY;
  pointer.classList.toggle('over', !!event.target.closest('a, button, summary'));
  pointer.classList.add('active');
  if (!pointerFrame) pointerFrame = requestAnimationFrame(follow);
}, {passive: true});
root.addEventListener('pointerleave', hidePointer);
window.addEventListener('blur', hidePointer);
motion.addEventListener('change', hidePointer);
