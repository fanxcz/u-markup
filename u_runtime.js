/** U Runtime — no HTML templates, innerHTML or external stylesheet required. */
(function (global) {
  'use strict';

  const palettes = Object.freeze({
    'dark-glass': {
      bg: '#090b10', text: '#edf2ff', muted: '#9aa8c2',
      border: 'rgba(255,255,255,.13)', card: 'rgba(255,255,255,.055)',
      glow: 'rgba(103,91,255,.22)', accent: '#a18cff', secondary: '#58d8ed',
      gradient: 'linear-gradient(115deg,#8667ff,#28c7e9)'
    },
    'cyber-neon': {
      bg: '#080915', text: '#f6f1ff', muted: '#b3abc9',
      border: 'rgba(245,80,209,.27)', card: 'rgba(50,22,82,.25)',
      glow: 'rgba(238,49,224,.24)', accent: '#ff58d6', secondary: '#5fffe5',
      gradient: 'linear-gradient(115deg,#ff4fc9,#855cff,#44ffe5)'
    }
  });

  const el = (tag, style = {}, text = null) => {
    const node = document.createElement(tag);
    Object.assign(node.style, style);
    if (text !== null) node.textContent = text;
    return node;
  };

  function inline(parent, text, base = {}) {
    // Never pass user content to an HTML parser. Interpret only **bold** and inline code.
    const pattern = /(\*\*([^*\n]+)\*\*|[\x60]([^\x60\n]+)[\x60])/g;
    let position = 0;
    let match;
    while ((match = pattern.exec(text)) !== null) {
      if (match.index > position) parent.appendChild(document.createTextNode(text.slice(position, match.index)));
      if (match[2] !== undefined) {
        parent.appendChild(el('strong', { fontWeight: '750' }, match[2]));
      } else {
        parent.appendChild(el('code', {
          fontFamily: 'ui-monospace, SFMono-Regular, Consolas, monospace',
          fontSize: '.87em', borderRadius: '6px', padding: '2px 6px',
          color: base.accent || '#a18cff', background: 'rgba(128,128,160,.17)'
        }, match[3]));
      }
      position = pattern.lastIndex;
    }
    if (position < text.length) parent.appendChild(document.createTextNode(text.slice(position)));
  }

  function addHover(node, normal, hovered) {
    node.addEventListener('mouseenter', () => Object.assign(node.style, hovered));
    node.addEventListener('mouseleave', () => Object.assign(node.style, normal));
  }

  function applyTheme(view, name) {
    const p = palettes[name] || palettes['dark-glass'];
    const background = 'radial-gradient(ellipse at 18% 0%, ' + p.glow +
      ' 0%, transparent 52%), radial-gradient(ellipse at 88% 40%, ' + p.glow +
      ' 0%, transparent 45%), ' + p.bg;
    Object.assign(document.body.style, {
      margin: '0', minHeight: '100vh', background, color: p.text,
      fontFamily: 'Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif',
      lineHeight: '1.65', WebkitFontSmoothing: 'antialiased'
    });
    view.palette = p;
    view.theme = name;
  }

  function render(ast, mount = document.body) {
    if (!ast || ast.format !== 'u-ast' || ast.version !== 1 || !Array.isArray(ast.children)) {
      throw new Error('Invalid U AST (expected u-ast version 1)');
    }
    const app = ast.children[0];
    if (!app || app.type !== 'app' || !Array.isArray(app.children)) throw new Error('Missing @app node');
    const view = { theme: '', palette: null };
    applyTheme(view, app.attrs?.theme || 'dark-glass');
    document.title = app.attrs?.title || 'U Application';
    const root = el('main', { maxWidth: '1160px', margin: '0 auto', padding: '28px clamp(18px, 5vw, 72px) 72px' });
    root.setAttribute('aria-label', document.title);
    const toolbar = el('div', { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '48px', gap: '14px' });
    const logo = el('div', { fontSize: '22px', fontWeight: '900', letterSpacing: '-1px' }, 'U / MARKUP');
    const switcher = el('button', {
      cursor: 'pointer', padding: '10px 16px', borderRadius: '999px', fontWeight: '650',
      border: '1px solid ' + view.palette.border, background: view.palette.card,
      color: view.palette.text, backdropFilter: 'blur(12px)', transition: 'transform .2s ease'
    }, '◐ Switch theme');
    switcher.type = 'button';
    switcher.setAttribute('aria-label', 'Switch between dark glass and cyber neon themes');
    addHover(switcher, { transform: 'translateY(0)' }, { transform: 'translateY(-3px)' });
    switcher.addEventListener('click', () => {
      view.theme = view.theme === 'dark-glass' ? 'cyber-neon' : 'dark-glass';
      applyTheme(view, view.theme);
      root.replaceChildren(toolbar, ...app.children.map((node) => build(node, view)));
      responsive();
      logo.style.color = view.palette.text;
      Object.assign(switcher.style, { color: view.palette.text, background: view.palette.card, borderColor: view.palette.border });
    });
    toolbar.append(logo, switcher);
    root.appendChild(toolbar);
    for (const child of app.children) root.appendChild(build(child, view));
    mount.replaceChildren(root);
    responsive();
    return root;
  }

  function build(node, view) {
    if (!node || typeof node.type !== 'string') throw new Error('Malformed U AST node');
    const p = view.palette;
    const cardStyle = {
      borderRadius: '24px', padding: '28px', background: p.card,
      border: '1px solid ' + p.border, backdropFilter: 'blur(12px)',
      boxShadow: '0 20px 70px rgba(0,0,0,.17)', minWidth: '0',
      transition: 'transform .22s ease, box-shadow .22s ease'
    };
    let item;
    switch (node.type) {
      case 'hero':
        item = el('header', { textAlign: 'center', padding: '70px 0 90px', maxWidth: '850px', margin: 'auto' });
        break;
      case 'section':
        item = el('section', { padding: '42px 0' });
        if (node.attrs?.id) item.id = node.attrs.id;
        break;
      case 'grid':
        item = el('div', {
          display: 'grid', gridTemplateColumns: 'repeat(' + Math.max(1, Math.min(6, Number(node.attrs?.cols || 2))) + ',minmax(0,1fr))',
          gap: '20px', padding: '12px 0'
        });
        item.dataset.uGrid = String(node.attrs?.cols || 2);
        break;
      case 'card':
        item = el('article', cardStyle);
        addHover(item, { transform: 'translateY(0)' }, { transform: 'translateY(-5px)' });
        break;
      case 'row':
        item = el('div', { display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'center', gap: '14px', margin: '26px 0' });
        break;
      case 'footer':
        item = el('footer', { textAlign: 'center', color: p.muted, padding: '46px 0 10px', marginTop: '50px', borderTop: '1px solid ' + p.border });
        break;
      case 'badge':
        item = el('span', {
          display: 'inline-block', padding: '6px 13px', borderRadius: '999px',
          border: '1px solid ' + p.border, background: p.card,
          fontSize: '12px', fontWeight: '800', letterSpacing: '.08em', color: p.secondary
        }, node.text || '');
        break;
      case 'button': {
        const hasLink = typeof node.href === 'string';
        item = el(hasLink ? 'a' : 'button', {
          display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
          padding: '13px 22px', borderRadius: '13px', textDecoration: 'none',
          font: '700 15px/1.3 Inter, system-ui, sans-serif', cursor: 'pointer',
          border: node.variant === 'glass' ? '1px solid ' + p.border : '1px solid transparent',
          color: node.variant === 'glass' ? p.text : '#fff',
          background: node.variant === 'glass' ? p.card : p.gradient,
          boxShadow: node.variant === 'glass' ? 'none' : '0 14px 36px ' + p.glow,
          transition: 'transform .2s ease, filter .2s ease'
        }, node.text || '');
        if (hasLink) {
          item.setAttribute('href', node.href);
          if (/^https?:\/\//i.test(node.href)) {
            item.target = '_blank';
            item.rel = 'noopener noreferrer';
          }
        } else {
          item.type = 'button';
        }
        addHover(item, { transform: 'translateY(0)', filter: 'brightness(1)' }, { transform: 'translateY(-3px)', filter: 'brightness(1.13)' });
        break;
      }
      case 'heading': {
        const level = Math.max(1, Math.min(3, node.level || 2));
        const size = ['clamp(2.8rem, 8vw, 5.6rem)', 'clamp(1.7rem, 3.8vw, 2.6rem)', '1.3rem'][level - 1];
        item = el('h' + level, {
          fontSize: size, lineHeight: level === 1 ? '1.08' : '1.2',
          margin: level === 1 ? '16px 0 24px' : '10px 0 18px',
          fontWeight: '850', letterSpacing: '-.045em', overflowWrap: 'anywhere'
        });
        inline(item, String(node.text || ''), p);
        break;
      }
      case 'paragraph':
        item = el('p', { color: p.muted, fontSize: 'clamp(.97rem, 2vw, 1.07rem)', lineHeight: '1.78', margin: '10px 0 18px', overflowWrap: 'anywhere' });
        inline(item, String(node.text || ''), p);
        break;
      default:
        throw new Error('Unknown U node: ' + node.type);
    }
    if (Array.isArray(node.children)) {
      for (const child of node.children) item.appendChild(build(child, view));
    }
    return item;
  }

  function responsive() {
    // Responsive sizing without a style sheet or <style> element.
    const width = document.documentElement.clientWidth;
    document.querySelectorAll('[data-u-grid]').forEach((grid) => {
      const columns = Number(grid.dataset.uGrid) || 2;
      grid.style.gridTemplateColumns = 'repeat(' + (width < 660 ? 1 : width < 960 ? Math.min(columns, 2) : columns) + ', minmax(0,1fr))';
    });
  }

  async function load(url = 'site.ast.json', mount = document.body) {
    const response = await fetch(url);
    if (!response.ok) throw new Error('Cannot load U AST: HTTP ' + response.status);
    const ast = await response.json();
    const result = render(ast, mount);
    responsive();
    return result;
  }

  function boot() {
    const path = new URL(document.currentScript?.src || location.href).searchParams.get('ast') || 'site.ast.json';
    load(path).catch((error) => {
      const message = el('pre', { color: '#ff9dad', padding: '32px', whiteSpace: 'pre-wrap' }, String(error));
      document.body.replaceChildren(message);
      console.error(error);
    });
  }

  global.URuntime = { render, load, palettes };
  global.addEventListener('resize', responsive, { passive: true });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot, { once: true });
  else boot();
})(window);
