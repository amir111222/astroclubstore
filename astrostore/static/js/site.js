(() => {
  "use strict";

  document.querySelectorAll("[data-category-dropdown]").forEach((item) => {
    const toggle = item.querySelector("[data-category-toggle]");
    const menu = item.querySelector(".nav-category-menu");
    if (!toggle || !menu) return;
    let pinnedOpen = false;
    let hovered = false;
    let suppressFocusOpen = false;
    const setOpen = (open) => {
      item.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      menu.hidden = !open;
    };
    toggle.addEventListener("click", () => {
      pinnedOpen = !pinnedOpen;
      setOpen(pinnedOpen || hovered);
    });
    item.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse") { hovered = true; setOpen(true); }
    });
    item.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "mouse") { hovered = false; if (!pinnedOpen) setOpen(false); }
    });
    item.addEventListener("focusin", (event) => {
      if (suppressFocusOpen && event.target === toggle) { suppressFocusOpen = false; return; }
      setOpen(true);
    });
    item.addEventListener("focusout", (event) => {
      if (!item.contains(event.relatedTarget) && !pinnedOpen) setOpen(false);
    });
    document.addEventListener("click", (event) => {
      if (!item.contains(event.target)) { pinnedOpen = false; hovered = false; setOpen(false); }
    });
    item.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        pinnedOpen = false;
        hovered = false;
        setOpen(false);
        suppressFocusOpen = true;
        toggle.focus();
      }
    });
  });

  const menuToggle = document.querySelector("[data-menu-toggle]");
  const menu = document.getElementById("main-navigation");
  if (menuToggle && menu) {
    menuToggle.addEventListener("click", () => {
      const open = menuToggle.getAttribute("aria-expanded") !== "true";
      menuToggle.setAttribute("aria-expanded", String(open));
      menu.classList.toggle("is-open", open);
    });
  }

  const filterToggle = document.querySelector("[data-filter-toggle]");
  const filterPanel = document.getElementById("listing-filters");
  const filterScrim = document.querySelector("[data-filter-scrim]");
  const filterClose = document.querySelector("[data-filter-close]");
  if (filterToggle && filterPanel) {
    const setFilterOpen = (open) => {
      filterToggle.setAttribute("aria-expanded", String(open));
      filterPanel.classList.toggle("is-open", open);
      if (filterScrim) {
        filterScrim.hidden = !open;
        filterScrim.classList.toggle("is-open", open);
      }
      document.body.classList.toggle("filter-drawer-open", open);
    };
    filterToggle.addEventListener("click", () => {
      setFilterOpen(filterToggle.getAttribute("aria-expanded") !== "true");
    });
    filterClose?.addEventListener("click", () => setFilterOpen(false));
    filterScrim?.addEventListener("click", () => setFilterOpen(false));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && filterPanel.classList.contains("is-open")) {
        setFilterOpen(false);
        filterToggle.focus();
      }
    });
  }

  const slider = document.querySelector("[data-banner-slider]");
  if (slider) {
    const track = slider.querySelector("[data-banner-track]");
    const slides = Array.from(slider.querySelectorAll("[data-banner-slide]"));
    const dots = Array.from(slider.querySelectorAll("[data-banner-dot]"));
    const prev = slider.querySelector("[data-banner-prev]");
    const next = slider.querySelector("[data-banner-next]");
    if (track && slides.length) {
      let active = 0;
      let timer = null;
      let looping = false;
      let motion = 0;
      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const loop = slides.length > 1;
      if (loop) {
        const head = slides[0].cloneNode(true);
        const tail = slides[slides.length - 1].cloneNode(true);
        [head, tail].forEach((clone) => {
          clone.dataset.bannerClone = "true";
          clone.setAttribute("aria-hidden", "true");
          clone.removeAttribute("aria-current");
        });
        track.appendChild(head);
        track.insertBefore(tail, slides[0]);
      }
      const units = () => slider.getBoundingClientRect().width || 1;
      const slot = () => (loop ? active + 1 : active);
      const setOffset = (px, animate) => {
        track.style.transition = animate && !reducedMotion ? "transform .45s cubic-bezier(.22,.61,.36,1)" : "none";
        track.style.transform = `translate3d(${px}px, 0, 0)`;
      };
      const sync = () => {
        slides.forEach((slide, i) => {
          const current = i === active;
          slide.setAttribute("aria-hidden", String(!current));
          if (current) slide.setAttribute("aria-current", "true");
          else slide.removeAttribute("aria-current");
        });
        dots.forEach((dot, i) => {
          if (i === active) dot.setAttribute("aria-current", "true");
          else dot.removeAttribute("aria-current");
        });
      };
      const settle = () => {
        looping = false;
        setOffset(-slot() * units(), false);
      };
      const go = (index, restart = true) => {
        const count = slides.length;
        const nextIndex = ((index % count) + count) % count;
        let toSlot = loop ? nextIndex + 1 : nextIndex;
        if (loop && active === 0 && nextIndex === count - 1) toSlot = 0;
        if (loop && active === count - 1 && nextIndex === 0) toSlot = count + 1;
        active = nextIndex;
        looping = loop && (toSlot === 0 || toSlot === count + 1);
        const token = ++motion;
        sync();
        setOffset(-toSlot * units(), true);
        if (restart) start();
        if (!looping) return;
        const finish = (event) => {
          if (token !== motion) return;
          if (event && event.propertyName && event.propertyName !== "transform") return;
          track.removeEventListener("transitionend", finish);
          settle();
        };
        track.addEventListener("transitionend", finish);
        window.setTimeout(finish, 520);
      };
      const stop = () => { if (timer) window.clearInterval(timer); timer = null; };
      const start = () => {
        stop();
        if (!reducedMotion && loop) timer = window.setInterval(() => go(active + 1, false), 5000);
      };
      dots.forEach((dot) => dot.addEventListener("click", () => go(Number(dot.dataset.bannerDot) || 0)));
      prev?.addEventListener("click", () => go(active - 1));
      next?.addEventListener("click", () => go(active + 1));
      slider.addEventListener("mouseenter", stop);
      slider.addEventListener("mouseleave", start);
      slider.addEventListener("focusin", stop);
      slider.addEventListener("focusout", (event) => {
        if (!slider.contains(event.relatedTarget)) start();
      });
      let drag = null;
      let suppressClickUntil = 0;
      const endDrag = (event) => {
        if (!drag || drag.id !== event.pointerId) return;
        const deltaX = event.clientX - drag.x;
        const deltaY = event.clientY - drag.y;
        const elapsed = Math.max(1, Date.now() - drag.t);
        const width = units();
        const velocity = deltaX / elapsed;
        const dragged = Boolean(drag.moved);
        slider.classList.remove("is-dragging");
        try { slider.releasePointerCapture(event.pointerId); } catch (_) {}
        drag = null;
        if (!dragged || Math.abs(deltaX) < Math.abs(deltaY) * 1.1) {
          go(active);
          return;
        }
        let steps = Math.round(-deltaX / width);
        if (steps === 0 && (Math.abs(deltaX) > width * 0.18 || Math.abs(velocity) > 0.45)) {
          steps = deltaX < 0 ? 1 : -1;
        }
        go(active + steps);
        if (dragged) suppressClickUntil = Date.now() + 500;
      };
      slider.addEventListener("pointerdown", (event) => {
        if (!loop) return;
        if (!event.isPrimary || (event.pointerType === "mouse" && event.button !== 0)) return;
        if (event.target.closest(".hero-nav, .banner-controls")) return;
        stop();
        motion += 1;
        settle();
        drag = { x: event.clientX, y: event.clientY, t: Date.now(), id: event.pointerId, moved: false, origin: -slot() * units() };
      });
      slider.addEventListener("pointermove", (event) => {
        if (!drag || drag.id !== event.pointerId) return;
        const deltaX = event.clientX - drag.x;
        const deltaY = event.clientY - drag.y;
        if (!drag.moved && Math.abs(deltaX) < 4 && Math.abs(deltaY) < 4) return;
        if (!drag.moved && Math.abs(deltaY) > Math.abs(deltaX) * 1.2) {
          drag = null;
          slider.classList.remove("is-dragging");
          start();
          return;
        }
        if (!drag.moved) {
          drag.moved = true;
          try { slider.setPointerCapture(event.pointerId); } catch (_) {}
          slider.classList.add("is-dragging");
        }
        setOffset(drag.origin + deltaX, false);
      });
      slider.addEventListener("pointerup", endDrag);
      window.addEventListener("pointerup", endDrag);
      slider.addEventListener("pointercancel", (event) => {
        if (!drag || drag.id !== event.pointerId) return;
        slider.classList.remove("is-dragging");
        try { slider.releasePointerCapture(event.pointerId); } catch (_) {}
        drag = null;
        go(active);
      });
      slider.addEventListener("click", (event) => {
        if (event.detail && Date.now() < suppressClickUntil) {
          event.preventDefault();
          event.stopPropagation();
          suppressClickUntil = 0;
        }
      }, true);
      slider.addEventListener("dragstart", (event) => event.preventDefault());
      window.addEventListener("resize", () => settle());
      settle();
      sync();
      start();
    }
  }

  const numberFormat = new Intl.NumberFormat("fa-IR");
  document.querySelectorAll("[data-variant-select]").forEach((select) => {
    const form = select.closest("form");
    const price = document.querySelector("[data-product-price]");
    const stock = document.querySelector("[data-product-stock]");
    const submit = form && form.querySelector('button[type="submit"]');
    const defaultPrice = price ? Number(price.dataset.defaultPrice || 0) : 0;
    const update = () => {
      const option = select.selectedOptions[0];
      if (!option || !option.value) {
        if (price) price.textContent = numberFormat.format(defaultPrice);
        if (stock) {
          stock.textContent = "یک گزینه را انتخاب کنید";
          stock.classList.remove("out");
        }
        if (submit) submit.disabled = true;
        return;
      }
      const available = Number(option.dataset.stock || 0) > 0;
      const amount = Number(option.dataset.price || defaultPrice);
      if (price) price.textContent = numberFormat.format(amount);
      if (stock) {
        stock.textContent = available ? "موجود" : "ناموجود";
        stock.classList.toggle("out", !available);
      }
      if (submit) submit.disabled = !available;
    };
    select.addEventListener("change", update);
    update();
  });

  document.querySelectorAll("[data-phone-input]").forEach((input) => {
    const map = "۰۱۲۳۴۵۶۷۸۹";
    const button = input.form && input.form.querySelector("[data-phone-submit]");
    const update = () => {
      let v = input.value.replace(/[۰-۹]/g, (d) => map.indexOf(d)).replace(/\D/g, "").slice(0, 11);
      if (v !== input.value) input.value = v;
      const ok = /^09\d{9}$/.test(v);
      if (button && button.getAttribute("aria-busy") !== "true") button.disabled = !ok;
      input.setAttribute("aria-invalid", v && !ok ? "true" : "false");
    };
    input.addEventListener("input", update);
    update();
  });

  document.querySelectorAll("[data-loading-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      const button = form.querySelector('button[type="submit"], button:not([type])');
      if (!button || button.disabled) return;
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      button.textContent = "در حال ثبت…";
    });
  });

  document.querySelectorAll("[data-resend-form]").forEach((form) => {
    const button = form.querySelector("[data-resend-button]");
    if (!button) return;
    let seconds = Math.max(0, Number(form.dataset.cooldown || 0));
    const label = "ارسال دوبارهٔ کد";
    const update = () => {
      button.disabled = seconds > 0;
      button.textContent = seconds > 0 ? label + " (" + numberFormat.format(seconds) + " ثانیه)" : label;
    };
    update();
    if (seconds > 0) {
      const timer = window.setInterval(() => {
        seconds -= 1;
        update();
        if (seconds <= 0) window.clearInterval(timer);
      }, 1000);
    }
  });

  document.querySelectorAll("[data-formset-add]").forEach((button) => {
    button.addEventListener("click", () => {
      const name = button.dataset.formsetAdd;
      const template = document.querySelector('[data-formset-template="' + name + '"]');
      const rows = document.querySelector('[data-formset="' + name + '"]');
      const total = document.getElementById("id_" + name + "-TOTAL_FORMS");
      if (!template || !rows || !total) return;
      const index = Number(total.value);
      rows.insertAdjacentHTML("beforeend", template.innerHTML.replaceAll("__prefix__", String(index)));
      total.value = String(index + 1);
    });
  });

  // ── Cart dropdown toggle ──────────────────────────────────────────────────
  document.querySelectorAll("[data-cart-dropdown]").forEach((wrap) => {
    const toggle = wrap.querySelector("[data-cart-toggle]");
    const dropdown = wrap.querySelector(".cart-dropdown");
    if (!toggle || !dropdown) return;
    const fit = () => {
      dropdown.style.transform = "";
      const rect = dropdown.getBoundingClientRect();
      const margin = 12;
      const width = document.documentElement.clientWidth;
      let shift = 0;
      if (rect.right > width - margin) shift = width - margin - rect.right;
      if (rect.left + shift < margin) shift = margin - rect.left;
      if (shift) dropdown.style.transform = "translateX(" + shift + "px)";
    };
    const open = () => { dropdown.hidden = false; toggle.setAttribute("aria-expanded", "true"); fit(); };
    window.addEventListener("resize", () => { if (!dropdown.hidden) fit(); });
    const close = () => { dropdown.hidden = true; toggle.setAttribute("aria-expanded", "false"); };
    toggle.addEventListener("click", () => dropdown.hidden ? open() : close());
    document.addEventListener("click", (e) => { if (!wrap.contains(e.target)) close(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
  });

  // ── Cart dropdown: "−" removes one unit ───────────────────────────────────
  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("[data-cart-dec]");
    if (!form) return;
    e.preventDefault();
    const btn = form.querySelector("button");
    if (btn) btn.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: new FormData(form),
        credentials: "same-origin",
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || "خطا");
      const body = form.closest("[data-cart-dropdown-body]");
      if (body) body.innerHTML = data.html;
      document.querySelectorAll("[data-cart-count]").forEach((el) => { el.textContent = data.cart_count; });
    } catch (err) {
      if (btn) btn.disabled = false;
      alert("حذف انجام نشد. دوباره تلاش کنید.");
    }
  });

  // ── Card +/- quantity ─────────────────────────────────────────────────────
  const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
  const toFaDigits = (value) => String(value).replace(/\d/g, (d) => FA_DIGITS[d]);
  const toEnDigits = (value) => String(value)
    .replace(/[۰-۹]/g, (d) => String(FA_DIGITS.indexOf(d)))
    .replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d));
  const parseQty = (input) => parseInt(toEnDigits(input.value).replace(/\D/g, ""), 10);
  const clampQty = (input) => {
    const max = parseInt(input.max, 10) || 99;
    const min = parseInt(input.min, 10) || 1;
    const next = Math.max(min, Math.min(max, parseQty(input) || min));
    input.value = toFaDigits(next);
    return next;
  };
  document.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-qty-dec],[data-qty-inc]");
    if (!btn) return;
    const input = btn.closest(".card-qty-control")?.querySelector(".card-qty-input");
    if (!input) return;
    const step = btn.hasAttribute("data-qty-inc") ? 1 : -1;
    input.value = toFaDigits((parseQty(input) || 1) + step);
    clampQty(input);
  });
  document.querySelectorAll(".card-qty-input").forEach((input) => {
    input.value = toFaDigits(parseQty(input) || 1);
    input.addEventListener("input", () => {
      const latin = toEnDigits(input.value).replace(/\D/g, "").slice(0, 2);
      input.value = toFaDigits(latin);
    });
    input.addEventListener("blur", () => clampQty(input));
  });
  document.querySelectorAll("[data-fa-digits]").forEach((input) => {
    const formatFa = () => {
      const latin = toEnDigits(input.value).replace(/\D/g, "");
      input.value = latin ? toFaDigits(latin) : "";
    };
    formatFa();
    input.addEventListener("input", formatFa);
    input.addEventListener("change", formatFa);
    input.form?.addEventListener("submit", () => {
      input.value = toEnDigits(input.value).replace(/\D/g, "");
    });
  });

  document.querySelectorAll("[data-product-gallery]").forEach((gallery) => {
    const main = gallery.querySelector("[data-gallery-main]");
    const thumbs = [...gallery.querySelectorAll("[data-gallery-thumb]")];
    if (!main || !thumbs.length) return;
    const showThumb = (thumb) => {
      const src = thumb.dataset.src;
      if (!src) return;
      main.src = src;
      main.alt = thumb.getAttribute("aria-label") || main.alt;
      thumbs.forEach((item) => item.removeAttribute("aria-current"));
      thumb.setAttribute("aria-current", "true");
    };
    const currentIndex = () => Math.max(0, thumbs.findIndex((thumb) => thumb.getAttribute("aria-current") === "true"));
    thumbs.forEach((thumb) => thumb.addEventListener("click", () => showThumb(thumb)));
    gallery.querySelector("[data-gallery-prev]")?.addEventListener("click", () => {
      showThumb(thumbs[(currentIndex() - 1 + thumbs.length) % thumbs.length]);
    });
    gallery.querySelector("[data-gallery-next]")?.addEventListener("click", () => {
      showThumb(thumbs[(currentIndex() + 1) % thumbs.length]);
    });
  });

  // ── Add-to-cart fetch + modal ─────────────────────────────────────────────
  const cartModal = document.getElementById("cart-added-modal");
  const cartModalName = document.getElementById("cart-modal-name");
  const cartCountEls = () => document.querySelectorAll("[data-cart-count]");

  function showCartModal(productName) {
    if (!cartModal) return;
    if (cartModalName) cartModalName.textContent = productName;
    cartModal.hidden = false;
    cartModal.querySelector("[data-modal-continue]")?.focus();
  }
  if (cartModal) {
    cartModal.querySelector("[data-modal-continue]")?.addEventListener("click", () => {
      cartModal.hidden = true;
    });
    cartModal.addEventListener("click", (e) => {
      if (e.target === cartModal) cartModal.hidden = true;
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !cartModal.hidden) cartModal.hidden = true;
    });
  }

  const priceBoard = document.querySelector("[data-price-board]");
  if (priceBoard) {
    const body = priceBoard.querySelector("[data-price-body]");
    const search = priceBoard.querySelector("[data-price-search]");
    const category = priceBoard.querySelector("[data-price-category]");
    const loadMore = priceBoard.querySelector("[data-load-more]");
    const count = priceBoard.querySelector("[data-price-count]");
    const listUrl = priceBoard.dataset.listUrl;
    let timer = 0;
    let requestSeq = 0;
    let abortCtl = null;
    const SEARCH_PAUSE_MS = 400;
    const params = () => {
      const q = new URLSearchParams();
      if (search && search.value.trim()) q.set("q", search.value.trim());
      if (category && category.value) q.set("category", category.value);
      return q;
    };
    const faNum = (value) => String(value).replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[d]);
    const refresh = (reset) => {
      const seq = ++requestSeq;
      const q = params();
      if (reset) q.set("offset", "0");
      else q.set("offset", loadMore.dataset.nextOffset || "0");
      q.set("partial", "1");
      if (reset && count) count.textContent = "در حال جست‌وجو…";
      priceBoard.setAttribute("aria-busy", "true");
      if (abortCtl) abortCtl.abort();
      abortCtl = new AbortController();
      fetch(`${listUrl}?${q.toString()}`, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        signal: abortCtl.signal,
      })
        .then((r) => r.text())
        .then((html) => {
          if (seq !== requestSeq) return;
          const empty = body.querySelector("[data-empty-row]");
          if (reset) {
            body.innerHTML = html.trim() || '<tr data-empty-row><td colspan="9">محصولی با این فیلتر پیدا نشد.</td></tr>';
          } else {
            if (empty) empty.remove();
            body.insertAdjacentHTML("beforeend", html);
          }
          const rows = body.querySelectorAll("[data-price-row]").length;
          const moreHint = loadMore;
          const pageSize = Number(priceBoard.dataset.pageSize || 25);
          const got = (html.match(/data-price-row/g) || []).length;
          const next = (reset ? 0 : Number(moreHint.dataset.nextOffset || 0)) + got;
          moreHint.dataset.nextOffset = String(next);
          moreHint.hidden = got < pageSize;
          if (count) count.textContent = rows ? `${faNum(rows)}${moreHint.hidden ? "" : "+"} محصول در فهرست` : "محصولی پیدا نشد.";
        })
        .catch((err) => {
          if (err && err.name === "AbortError") return;
        })
        .finally(() => {
          if (seq === requestSeq) priceBoard.removeAttribute("aria-busy");
        });
    };
    const scheduleSearch = (immediate) => {
      window.clearTimeout(timer);
      if (immediate) {
        refresh(true);
        return;
      }
      timer = window.setTimeout(() => refresh(true), SEARCH_PAUSE_MS);
    };
    const onTyped = (event) => {
      const value = event.target.value || "";
      const endedWord = /[\s\u200c،,.;]$/.test(value);
      scheduleSearch(endedWord);
    };
    search?.addEventListener("input", onTyped);
    search?.addEventListener("compositionend", () => scheduleSearch(false));
    search?.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        scheduleSearch(true);
      }
    });
    category?.addEventListener("change", () => scheduleSearch(true));
    priceBoard.querySelector("[data-price-filters]")?.addEventListener("submit", (event) => {
      event.preventDefault();
      refresh(true);
    });
    loadMore?.addEventListener("click", () => refresh(false));
    body?.addEventListener("submit", (event) => {
      const form = event.target.closest("[data-price-form]");
      if (!form) return;
      event.preventDefault();
      const row = form.closest("[data-price-row]");
      const errorEl = row?.querySelector("[data-price-error]");
      const effective = row?.querySelector("[data-effective]");
      const btn = form.querySelector("button[type=submit]");
      if (errorEl) { errorEl.hidden = true; errorEl.textContent = ""; }
      row?.classList.add("is-updating");
      if (btn) btn.disabled = true;
      fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest" },
      })
        .then((r) => r.json().then((data) => ({ ok: r.ok, data })))
        .then(({ ok, data }) => {
          if (!ok || !data.ok) {
            if (errorEl) { errorEl.hidden = false; errorEl.textContent = data.error || "ذخیره نشد."; }
            return;
          }
          row?.classList.add("is-saved");
          if (effective) effective.textContent = faNum(Number(data.effective_toman).toLocaleString("en-US"));
          window.setTimeout(() => row?.classList.remove("is-saved"), 1600);
        })
        .catch(() => {
          if (errorEl) { errorEl.hidden = false; errorEl.textContent = "ارتباط با سرور برقرار نشد."; }
        })
        .finally(() => {
          row?.classList.remove("is-updating");
          if (btn) btn.disabled = false;
        });
    });
  }

  const inventoryBoard = document.querySelector("[data-inventory-board]");
  if (inventoryBoard) {
    const faStock = (value) => String(value).replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[d]);
    const qtyOf = (row) => row?.querySelector(".inventory-qty-input");
    const setQtyButtons = (row) => {
      const input = qtyOf(row);
      const minus = row?.querySelector("[data-inventory-dec]");
      const value = Number(toEnDigits(input?.value || "0").replace(/\D/g, "") || 0);
      if (minus) minus.disabled = value <= 0;
    };
    const applyStock = (row, stock, low) => {
      const current = row.querySelector("[data-inventory-stock]");
      const input = qtyOf(row);
      if (current) current.textContent = faStock(stock);
      if (input) input.value = faStock(stock);
      setQtyButtons(row);
      row.classList.toggle("is-low", Boolean(low));
    };
    const saveRow = (row) => {
      const form = row?.querySelector("[data-inventory-form]");
      if (!form) return;
      const errorEl = row.querySelector("[data-inventory-error]");
      const body = new FormData(form);
      const qty = qtyOf(row);
      if (qty) body.set("quantity", toEnDigits(qty.value).replace(/\D/g, ""));
      if (errorEl) { errorEl.hidden = true; errorEl.textContent = ""; }
      row.classList.add("is-updating");
      fetch(form.action || window.location.href, {
        method: "POST",
        body,
        headers: { "X-Requested-With": "XMLHttpRequest" },
      })
        .then((r) => r.json().then((data) => ({ ok: r.ok, data })))
        .then(({ ok, data }) => {
          if (!ok || !data.ok) {
            if (errorEl) { errorEl.hidden = false; errorEl.textContent = data.error || "ذخیره نشد."; }
            return;
          }
          applyStock(row, data.stock, data.low);
          row.classList.add("is-saved");
          window.setTimeout(() => row.classList.remove("is-saved"), 1200);
        })
        .catch(() => {
          if (errorEl) { errorEl.hidden = false; errorEl.textContent = "ارتباط با سرور برقرار نشد."; }
        })
        .finally(() => row.classList.remove("is-updating"));
    };
    inventoryBoard.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-inventory-dec],[data-inventory-inc]");
      if (!btn) return;
      event.preventDefault();
      const row = btn.closest("[data-inventory-row]");
      const input = qtyOf(row);
      if (!input) return;
      const current = Number(toEnDigits(input.value).replace(/\D/g, "") || 0);
      const next = Math.max(0, current + (btn.hasAttribute("data-inventory-inc") ? 1 : -1));
      input.value = faStock(next);
      setQtyButtons(row);
    });
    inventoryBoard.addEventListener("input", (event) => {
      if (event.target.matches(".inventory-qty-input")) setQtyButtons(event.target.closest("[data-inventory-row]"));
    });
    inventoryBoard.addEventListener("submit", (event) => {
      const form = event.target.closest("[data-inventory-form]");
      if (!form) return;
      event.preventDefault();
      saveRow(form.closest("[data-inventory-row]"));
    });
  }

  // forms on product card (data-card-cart) and product detail (data-add-to-cart)
  document.addEventListener("submit", (e) => {
    const form = e.target.closest("[data-card-cart],[data-add-to-cart]");
    if (!form) return;
    e.preventDefault();
    const btn = form.querySelector("button[type=submit]");
    const productName = form.closest("[data-product-name]")?.dataset.productName
      || form.closest(".product-card")?.querySelector("h3 a")?.textContent?.trim()
      || form.closest(".product-info")?.querySelector("h1")?.textContent?.trim()
      || "محصول";
    const origText = btn ? btn.textContent : "";
    if (btn) { btn.disabled = true; btn.textContent = "در حال افزودن…"; }
    const body = new FormData(form);
    const qtyInput = form.querySelector(".card-qty-input");
    if (qtyInput) body.set("quantity", String(parseQty(qtyInput) || 1));
    fetch(form.action, {
      method: "POST",
      body,
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then((r) => r.json())
      .then((data) => {
        if (data.ok) {
          cartCountEls().forEach((el) => { el.textContent = data.cart_count; });
          showCartModal(productName);
        } else {
          alert(data.error || "خطا در افزودن به سبد");
        }
      })
      .catch(() => { alert("خطا در ارتباط با سرور"); })
      .finally(() => {
        if (btn) { btn.disabled = false; btn.textContent = origText; }
      });
  });

})();