/* SportyBella demo storefront runtime — cart, drawer, search, menus.
   Data comes from js/catalog.js (window.SB_DATA). Demo only: checkout is mocked. */
(function () {
  'use strict';

  var DATA = window.SB_DATA || { products: [], collections: [], settings: {} };
  var FREE_SHIP_CENTS = 4999;
  var CART_KEY = 'sb_demo_cart_v1';
  // pages live at three depths (/, /collections/, /products/) — compute the prefix back to root
  var BASE = /\/(collections|products)\/[^\/]*$/.test(location.pathname) ? '../' : '';

  /* ---------- helpers ---------- */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function money(cents) { return '$' + (cents / 100).toFixed(2); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function productByHandle(h) {
    for (var i = 0; i < DATA.products.length; i++) if (DATA.products[i].handle === h) return DATA.products[i];
    if (DATA.hero && DATA.hero.handle === h) return DATA.hero;
    return null;
  }
  function imgUrl(src, w) {
    if (!src) return '';
    if (src.indexOf('cdn.shopify.com') !== -1) {
      return src + (src.indexOf('?') === -1 ? '?' : '&') + 'width=' + w;
    }
    return src;
  }
  window.SB_IMG = imgUrl;

  /* ---------- live region announcements ---------- */
  var live = document.createElement('div');
  live.setAttribute('role', 'status');
  live.setAttribute('aria-live', 'polite');
  live.className = 'sr-only';
  document.body.appendChild(live);
  function announce(msg) { live.textContent = ''; setTimeout(function () { live.textContent = msg; }, 40); }

  var toastEl = document.createElement('div');
  toastEl.className = 'toast';
  toastEl.setAttribute('role', 'status');
  document.body.appendChild(toastEl);
  var toastTimer;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.setAttribute('data-show', 'true');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.removeAttribute('data-show'); }, 2600);
  }

  /* ---------- focus trap ---------- */
  function trapFocus(container, onClose) {
    var focusables = 'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])';
    function handler(e) {
      if (e.key === 'Escape') { onClose(); return; }
      if (e.key !== 'Tab') return;
      var items = $all(focusables, container).filter(function (el) { return el.offsetParent !== null; });
      if (!items.length) return;
      var first = items[0], last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
    container.addEventListener('keydown', handler);
    return function () { container.removeEventListener('keydown', handler); };
  }

  var lastTrigger = null;
  function openLayer(root, panelSel) {
    lastTrigger = document.activeElement;
    root.setAttribute('data-open', 'true');
    document.body.style.overflow = 'hidden';
    var first = $(panelSel + ' input, ' + panelSel + ' button, ' + panelSel + ' a', root) || $(panelSel, root);
    if (first) first.focus();
  }
  function closeLayer(root) {
    root.removeAttribute('data-open');
    document.body.style.overflow = '';
    if (lastTrigger) { lastTrigger.focus(); lastTrigger = null; }
  }

  /* ---------- cart state ---------- */
  function readCart() {
    try { return JSON.parse(localStorage.getItem(CART_KEY)) || []; } catch (e) { return []; }
  }
  function writeCart(items) { localStorage.setItem(CART_KEY, JSON.stringify(items)); renderCartUI(items); }
  function cartCount(items) { return items.reduce(function (n, l) { return n + l.qty; }, 0); }
  function cartSubtotal(items) { return items.reduce(function (n, l) { return n + l.price * l.qty; }, 0); }

  function addToCart(handle, opts) {
    opts = opts || {};
    var p = productByHandle(handle);
    if (!p) return;
    var items = readCart();
    var variant = opts.variant || '';
    var personalization = opts.personalization || '';
    var key = handle + '|' + variant + '|' + personalization;
    var line = null;
    for (var i = 0; i < items.length; i++) if (items[i].key === key) line = items[i];
    if (line) { line.qty += (opts.qty || 1); }
    else {
      items.push({
        key: key, handle: handle, title: p.title, variant: variant,
        personalization: personalization,
        price: Math.round(parseFloat(p.price) * 100),
        image: (p.images && p.images[0] && p.images[0].src) || '',
        qty: opts.qty || 1
      });
    }
    writeCart(items);
    announce(p.title + ' added to your bag.');
    openCartDrawer();
  }
  window.SB_ADD = addToCart;

  /* ---------- cart drawer ---------- */
  var drawerRoot = $('#cart-drawer');
  function openCartDrawer() { if (drawerRoot) { renderCartUI(readCart()); openLayer(drawerRoot, '.drawer'); } }
  function closeCartDrawer() { if (drawerRoot) closeLayer(drawerRoot); }

  function renderCartUI(items) {
    $all('[data-cart-count]').forEach(function (el) {
      var n = cartCount(items);
      el.textContent = n;
      el.setAttribute('data-zero', n === 0 ? 'true' : 'false');
    });
    if (!drawerRoot) return;

    var sub = cartSubtotal(items);
    var meter = $('.ship-meter', drawerRoot);
    if (meter) {
      var msg = $('p', meter), fill = $('.meter-fill', meter);
      var pct = Math.min(100, Math.round(sub / FREE_SHIP_CENTS * 100));
      fill.style.width = pct + '%';
      fill.classList.toggle('full', sub >= FREE_SHIP_CENTS);
      var track = $('.meter-track', meter);
      track.setAttribute('aria-valuenow', pct);
      if (sub >= FREE_SHIP_CENTS) {
        msg.className = 'unlocked';
        msg.innerHTML = '&#127942; You unlocked <strong style="color:inherit">FREE shipping</strong>!';
      } else {
        msg.className = '';
        msg.innerHTML = 'You’re <strong>' + money(FREE_SHIP_CENTS - sub) + '</strong> away from FREE shipping';
      }
    }

    var list = $('.drawer-items', drawerRoot);
    if (items.length === 0) {
      list.innerHTML =
        '<div class="cart-empty">' +
        '<p>Your bag is empty.</p>' +
        '<a class="btn" href="' + BASE + 'collections/all.html">Shop by Sport</a>' +
        '</div>';
    } else {
      list.innerHTML = items.map(function (l) {
        return '<div class="cart-line">' +
          '<img src="' + esc(imgUrl(l.image, 160)) + '" alt="" width="76" height="76">' +
          '<div>' +
            '<h3>' + esc(l.title) + '</h3>' +
            (l.variant ? '<p class="variant">' + esc(l.variant) + '</p>' : '') +
            (l.personalization ? '<p class="variant">Personalized: “' + esc(l.personalization) + '”</p>' : '') +
            '<div class="qty" data-key="' + esc(l.key) + '">' +
              '<button type="button" data-d="-1" aria-label="Decrease quantity of ' + esc(l.title) + '">&minus;</button>' +
              '<input inputmode="numeric" value="' + l.qty + '" aria-label="Quantity of ' + esc(l.title) + '" readonly>' +
              '<button type="button" data-d="1" aria-label="Increase quantity of ' + esc(l.title) + '">+</button>' +
            '</div>' +
          '</div>' +
          '<div style="text-align:right">' +
            '<p class="line-price">' + money(l.price * l.qty) + '</p>' +
            '<button type="button" class="line-remove" data-remove="' + esc(l.key) + '">Remove</button>' +
          '</div>' +
        '</div>';
      }).join('');
    }

    var subEl = $('[data-subtotal]', drawerRoot);
    if (subEl) subEl.textContent = money(sub);
    var checkoutBtn = $('[data-checkout]', drawerRoot);
    if (checkoutBtn) checkoutBtn.toggleAttribute('disabled', items.length === 0);
  }

  if (drawerRoot) {
    drawerRoot.addEventListener('click', function (e) {
      var t = e.target;
      if (t.closest('.drawer-scrim') || t.closest('[data-close-cart]')) { closeCartDrawer(); return; }
      var rm = t.closest('[data-remove]');
      if (rm) {
        var items = readCart().filter(function (l) { return l.key !== rm.getAttribute('data-remove'); });
        writeCart(items);
        announce('Item removed from bag.');
        return;
      }
      var qbtn = t.closest('.qty button');
      if (qbtn) {
        var key = qbtn.parentElement.getAttribute('data-key');
        var d = parseInt(qbtn.getAttribute('data-d'), 10);
        var its = readCart();
        for (var i = 0; i < its.length; i++) {
          if (its[i].key === key) {
            its[i].qty += d;
            if (its[i].qty <= 0) its.splice(i, 1);
            break;
          }
        }
        writeCart(its);
        return;
      }
      if (t.closest('[data-checkout]') || t.closest('.express-btn')) {
        toast('Demo preview — checkout is disabled. On the live store this opens Shopify’s secure checkout.');
      }
    });
    trapFocus($('.drawer', drawerRoot), closeCartDrawer);
  }

  $all('[data-open-cart]').forEach(function (btn) {
    btn.addEventListener('click', function (e) { e.preventDefault(); openCartDrawer(); });
  });

  /* ---------- quick add (product cards) ---------- */
  document.addEventListener('click', function (e) {
    var qa = e.target.closest('[data-quick-add]');
    if (qa) {
      e.preventDefault();
      var handle = qa.getAttribute('data-quick-add');
      var p = productByHandle(handle);
      if (p && ((p.options && p.options.length) || p.personalizable)) {
        window.location.href = BASE + 'products/' + encodeURIComponent(handle) + '.html';
        return;
      }
      addToCart(handle);
    }
  });

  /* ---------- search overlay ---------- */
  var searchRoot = $('#search-overlay');
  function openSearch() { if (searchRoot) { openLayer(searchRoot, '.search-panel'); $('#search-input').focus(); } }
  function closeSearch() { if (searchRoot) closeLayer(searchRoot); }

  function searchCatalog(q) {
    var terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    var pool = DATA.products.slice();
    if (DATA.hero) pool.push(DATA.hero);
    return pool.filter(function (p) {
      var hay = (p.title + ' ' + (p.product_type || '') + ' ' + (p.tags || []).join(' ') + ' ' + (p.sport || '')).toLowerCase();
      return terms.every(function (t) { return hay.indexOf(t) !== -1; }); // AND-match: every word must hit
    }).slice(0, 8);
  }

  if (searchRoot) {
    var input = $('#search-input');
    var resultsEl = $('.search-results', searchRoot);
    input.addEventListener('input', function () {
      var q = input.value.trim();
      var res = searchCatalog(q);
      if (!q) { resultsEl.innerHTML = ''; return; }
      if (!res.length) {
        resultsEl.innerHTML = '<p class="search-empty">No matches for “' + esc(q) + '” — try “baseball bracelet” or “soccer necklace”.</p>';
      } else {
        resultsEl.innerHTML = res.map(function (p) {
          var sale = p.compare_at_price && parseFloat(p.compare_at_price) > parseFloat(p.price);
          return '<a class="search-item" href="' + BASE + 'products/' + encodeURIComponent(p.handle) + '.html">' +
            '<img src="' + esc(imgUrl(p.images[0] && p.images[0].src, 120)) + '" alt="" width="56" height="56">' +
            '<span class="t">' + esc(p.title) + '</span>' +
            '<span class="p' + (sale ? ' now--sale' : '') + '">$' + esc(p.price) + '</span>' +
          '</a>';
        }).join('');
      }
      announce(res.length + ' result' + (res.length === 1 ? '' : 's') + ' for ' + q);
    });
    searchRoot.addEventListener('click', function (e) {
      if (e.target.closest('.drawer-scrim') || e.target.closest('[data-close-search]')) closeSearch();
    });
    trapFocus($('.search-panel', searchRoot), closeSearch);
  }
  $all('[data-open-search]').forEach(function (btn) {
    btn.addEventListener('click', openSearch);
  });
  document.addEventListener('keydown', function (e) {
    // Ctrl/Cmd+K (modifier required — avoids WCAG 2.1.4 single-key shortcut issues)
    if (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey)) {
      e.preventDefault(); openSearch();
    }
  });

  /* ---------- desktop nav dropdowns ---------- */
  $all('.nav-item').forEach(function (item) {
    var btn = $('.nav-link[aria-expanded]', item);
    if (!btn) return;
    function set(open) {
      item.setAttribute('data-open', open ? 'true' : 'false');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    btn.addEventListener('click', function () { set(item.getAttribute('data-open') !== 'true'); });
    item.addEventListener('pointerenter', function () { set(true); });
    item.addEventListener('pointerleave', function () { set(false); });
    item.addEventListener('focusout', function (e) { if (!item.contains(e.relatedTarget)) set(false); });
    item.addEventListener('keydown', function (e) { if (e.key === 'Escape') { set(false); btn.focus(); } });
  });

  /* ---------- mobile menu ---------- */
  var mm = $('#mobile-menu');
  if (mm) {
    $all('[data-open-menu]').forEach(function (b) {
      b.addEventListener('click', function () { openLayer(mm, '.mobile-menu__panel'); });
    });
    mm.addEventListener('click', function (e) {
      if (e.target.closest('.mobile-menu__scrim') || e.target.closest('[data-close-menu]')) closeLayer(mm);
    });
    trapFocus($('.mobile-menu__panel', mm), function () { closeLayer(mm); });
  }

  /* ---------- reveal on scroll ---------- */
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    $all('.reveal').forEach(function (el) { io.observe(el); });
  } else {
    $all('.reveal').forEach(function (el) { el.classList.add('in'); });
  }

  renderCartUI(readCart());
})();
