/* Hakimi Shop — interactions et animations (sans dépendance).
   Tout effet décoratif est coupé si l'appareil demande moins d'animations. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const store = {
    get(k) { try { return sessionStorage.getItem(k); } catch (_) { return null; } },
    set(k, v) { try { sessionStorage.setItem(k, v); } catch (_) {} },
  };
  const raf = (fn) => { let q = false; return (...a) => { if (q) return; q = true; requestAnimationFrame(() => { q = false; fn(...a); }); }; };
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ============================================================ navigation qui se pose + onglets mobiles */
  const nav = $("#nav"), tabbar = $("#tabbar");
  let lastY = scrollY;
  const onNav = raf(() => {
    const y = scrollY;
    nav && nav.classList.toggle("is-stuck", y > 30);
    if (tabbar) tabbar.classList.toggle("is-hidden", y > lastY + 4 && y > 300 && !document.body.classList.contains("has-buybar"));
    if (Math.abs(y - lastY) > 4) lastY = y;
  });
  addEventListener("scroll", onNav, { passive: true }); onNav();
  // remonte la barre d'onglets dès qu'on remonte un peu
  addEventListener("scroll", raf(() => { if (scrollY < lastY && tabbar) tabbar.classList.remove("is-hidden"); }), { passive: true });

  /* ============================================================ titres découpés mot par mot */
  $$(".split").forEach((el) => {
    if ($(".ln", el)) return; // lignes déjà posées dans la page
    const text = el.textContent.trim();
    el.setAttribute("aria-label", text);
    el.innerHTML = text.split(/\s+/).map((w, i) => `<span class="ln ln--w" aria-hidden="true"><span style="--i:${i}">${esc(w)}</span></span>`).join(" ");
  });

  /* ============================================================ apparitions au défilement */
  const reveal = (el) => el.classList.add("is-in");
  const io = "IntersectionObserver" in window && !reduce
    ? new IntersectionObserver((entries) => entries.forEach((e) => { if (e.isIntersecting) { reveal(e.target); io.unobserve(e.target); } }), { threshold: .12, rootMargin: "0px 0px -6% 0px" })
    : null;
  $$(".grid, .rail, .olist, .methods").forEach((g) => [...g.children].forEach((el, i) => {
    const t = el.matches("[data-reveal]") ? el : $("[data-reveal]", el);
    if (t && !t.style.getPropertyValue("--i")) t.style.setProperty("--i", i % 6);
  }));
  let pending = [];
  const sweep = raf(() => {
    if (!pending.length) return;
    pending = pending.filter((el) => {
      if (el.classList.contains("is-in")) return false;
      if (el.getBoundingClientRect().top < innerHeight * .94) { reveal(el); io && io.unobserve(el); return false; }
      return true;
    });
  });
  const startReveals = () => {
    pending = $$("[data-reveal], .split");
    pending.forEach((el) => (io ? io.observe(el) : reveal(el)));
    sweep();
  };
  addEventListener("scroll", sweep, { passive: true });

  /* ============================================================ intro animée (première visite) */
  let welcome = $("#welcome");
  const local = {
    get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (_) {} },
  };
  if (welcome && local.get("hk-intro") && welcome.dataset.force !== "1") {
    welcome.remove(); welcome = null; document.body.classList.remove("has-welcome");
  }
  const afterWelcome = [];
  const endWelcome = () => {
    if (!welcome || welcome.classList.contains("is-done")) return;
    welcome.classList.add("is-done");
    setTimeout(() => {
      welcome.classList.add("is-gone");
      document.body.classList.remove("has-welcome");
      startReveals(); afterWelcome.forEach((f) => f());
    }, reduce ? 0 : 480);
    setTimeout(() => welcome.remove(), reduce ? 100 : 1500);
  };
  if (welcome) {
    local.set("hk-intro", "1");
    const skip = $("#skipWelcome");
    skip.addEventListener("click", endWelcome);
    skip.focus({ preventScroll: true });
    addEventListener("keydown", (e) => e.key === "Escape" && endWelcome());
    welcome.addEventListener("click", (e) => { if (e.target === welcome) endWelcome(); });
    setTimeout(endWelcome, reduce ? 700 : 4300);
  } else {
    startReveals();
  }
  const whenReady = (fn) => (welcome ? afterWelcome.push(fn) : fn());

  /* ============================================================ images : apparition une fois chargées */
  $$(".fade-img").forEach((img) => {
    const done = () => img.classList.add("is-loaded");
    if (img.complete && img.naturalWidth) done(); else { img.addEventListener("load", done, { once: true }); img.addEventListener("error", done, { once: true }); }
  });

  /* ============================================================ progression + retour en haut */
  const bar = $("#progress"), toTop = $("#toTop");
  const onScroll = raf(() => {
    const max = document.documentElement.scrollHeight - innerHeight;
    bar && bar.style.setProperty("--p", max > 0 ? (scrollY / max).toFixed(4) : 0);
    toTop && toTop.classList.toggle("is-on", scrollY > innerHeight * 1.2);
  });
  addEventListener("scroll", onScroll, { passive: true }); onScroll();
  toTop && toTop.addEventListener("click", () => scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" }));

  /* ============================================================ relief 3D, reflets, boutons aimantés */
  if (finePointer && !reduce) {
    $$("[data-tilt]").forEach((el) => {
      const target = el.classList.contains("card") ? $(".card__poster", el) : el;
      const max = el.classList.contains("product__poster") ? 7 : 10;
      el.addEventListener("pointermove", (e) => {
        const r = target.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        target.style.transition = "transform .12s ease-out";
        target.style.transform = `perspective(900px) rotateY(${(px - .5) * max}deg) rotateX(${(.5 - py) * max}deg) translateY(-8px)`;
        target.style.setProperty("--gx", px * 100 + "%"); target.style.setProperty("--gy", py * 100 + "%");
      });
      el.addEventListener("pointerleave", () => { target.style.transition = "transform .7s cubic-bezier(.22,1,.36,1)"; target.style.transform = ""; });
    });
    $$(".magnetic").forEach((b) => {
      b.addEventListener("pointermove", (e) => {
        const r = b.getBoundingClientRect();
        b.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * .16}px, ${(e.clientY - r.top - r.height / 2) * .28}px)`;
      });
      b.addEventListener("pointerleave", () => (b.style.transform = ""));
    });
    $$(".plan").forEach((p) => p.addEventListener("pointermove", (e) => {
      const r = p.getBoundingClientRect();
      p.style.setProperty("--mx", e.clientX - r.left + "px"); p.style.setProperty("--my", e.clientY - r.top + "px");
    }));
  }

  /* ============================================================ onde au clic */
  if (!reduce) document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest(".btn");
    if (!b) return;
    const r = b.getBoundingClientRect(), d = Math.max(r.width, r.height);
    const s = document.createElement("span");
    s.className = "ripple";
    s.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
    b.appendChild(s); setTimeout(() => s.remove(), 650);
  });

  /* ============================================================ recherche plein écran (Ctrl K) */
  const finder = $("#finder");
  if (finder) {
    const input = $("input[type=search]", finder);
    let opener = null;
    const open = (from) => {
      opener = from || document.activeElement;
      finder.hidden = false; document.body.style.overflow = "hidden";
      setTimeout(() => input.focus(), 30);
    };
    const close = () => { finder.hidden = true; document.body.style.overflow = ""; opener && opener.focus && opener.focus(); };
    $$("[data-open-finder]").forEach((b) => b.addEventListener("click", () => open(b)));
    $$("[data-close-finder]", finder).forEach((b) => b.addEventListener("click", close));
    addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); finder.hidden ? open() : close(); }
      else if (e.key === "/" && finder.hidden && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); open(); }
      else if (e.key === "Escape" && !finder.hidden) close();
    });
  }

  /* ============================================================ suggestions instantanées */
  $$("form[data-suggest]").forEach((form) => {
    const input = $("input[type=search]", form), list = $(".suggest", form);
    let timer, ctrl, items = [], active = -1;
    const close = () => { list.hidden = true; input.setAttribute("aria-expanded", "false"); active = -1; };
    const highlight = (i) => {
      items.forEach((li, k) => li.setAttribute("aria-selected", k === i ? "true" : "false"));
      active = i;
      if (items[i]) { input.setAttribute("aria-activedescendant", items[i].id); items[i].scrollIntoView({ block: "nearest" }); }
      else input.removeAttribute("aria-activedescendant");
    };
    const render = (results, q) => {
      list.innerHTML = results.length
        ? results.map((r, i) => `<li role="option" id="${list.id}-${i}"><a href="${r.url}" style="--accent:${esc(r.color)}">${r.img ? `<img src="${r.img}" alt="">` : `<span class="suggest__gen">${esc(r.initial)}</span>`}<span><b>${esc(r.name)}</b><small>${esc(r.category)}</small></span><span class="suggest__price">${esc(r.price)}</span></a></li>`).join("") +
          `<li><a class="suggest__all" href="${form.action}?q=${encodeURIComponent(q)}">Voir tous les résultats</a></li>`
        : `<li class="suggest__empty">Rien pour « ${esc(q)} » pour l'instant. <a href="${HK.requestUrl}?app=${encodeURIComponent(q)}">Demandez-le-nous</a></li>`;
      items = $$("li[role=option]", list);
      list.hidden = false; input.setAttribute("aria-expanded", "true"); active = -1;
    };
    input.addEventListener("input", () => {
      clearTimeout(timer);
      const q = input.value.trim();
      if (q.length < 2) return close();
      timer = setTimeout(async () => {
        ctrl && ctrl.abort(); ctrl = new AbortController();
        try {
          const r = await fetch(`${HK.suggestUrl}?q=${encodeURIComponent(q)}`, { signal: ctrl.signal });
          if (r.ok) render((await r.json()).results, q);
        } catch (_) {}
      }, 150);
    });
    input.addEventListener("keydown", (e) => {
      if (list.hidden) return;
      if (e.key === "ArrowDown") { e.preventDefault(); highlight(Math.min(active + 1, items.length - 1)); }
      else if (e.key === "ArrowUp") { e.preventDefault(); highlight(Math.max(active - 1, 0)); }
      else if (e.key === "Enter" && items[active]) { e.preventDefault(); location.href = $("a", items[active]).href; }
      else if (e.key === "Escape" && !form.closest(".finder")) close();
    });
    document.addEventListener("click", (e) => { if (!form.contains(e.target) && !form.closest(".finder")) close(); });
  });

  /* ============================================================ vitrine : carrousel d'affiches */
  const spot = $("#spot");
  if (spot) {
    const slides = $$(".hx__slide", spot), dots = $$(".hx__dot", spot), amb = $$(".hx__ambient img");
    const halo = $(".hx__halo", spot), n = slides.length, DUR = 5500;
    let cur = 0, timer = null, sx = null, dragged = false;
    const show = (k) => {
      cur = (k + n) % n;
      slides.forEach((s, j) => {
        const d = (j - cur + n) % n;
        s.classList.toggle("is-on", d === 0);
        s.classList.toggle("is-next", n > 1 && d === 1);
        s.classList.toggle("is-prev", n > 2 && d === n - 1);
        s.tabIndex = d === 0 ? 0 : -1;
      });
      amb.forEach((a, j) => a.classList.toggle("is-on", j === cur));
      dots.forEach((d) => d.classList.remove("is-on"));
      void spot.offsetWidth; // relance la barre de progression
      if (dots[cur]) dots[cur].classList.add("is-on");
      if (halo) halo.style.setProperty("--accent", slides[cur].dataset.accent);
    };
    const play = () => { clearInterval(timer); if (!reduce && n > 1) timer = setInterval(() => show(cur + 1), DUR); };
    spot.style.setProperty("--dur", DUR / 1000 + "s");
    dots.forEach((d, j) => d.addEventListener("click", () => { show(j); play(); }));
    const prev = $("[data-spot-prev]", spot), next = $("[data-spot-next]", spot);
    if (prev) prev.addEventListener("click", () => { show(cur - 1); play(); });
    if (next) next.addEventListener("click", () => { show(cur + 1); play(); });
    // glisser au doigt ou à la souris
    spot.addEventListener("pointerdown", (e) => { sx = e.clientX; dragged = false; });
    spot.addEventListener("pointerup", (e) => {
      if (sx === null) return;
      const dx = e.clientX - sx; sx = null;
      if (Math.abs(dx) > 45) { dragged = true; show(cur + (dx < 0 ? 1 : -1)); play(); }
    });
    slides.forEach((s, j) => s.addEventListener("click", (e) => {
      if (dragged) { e.preventDefault(); dragged = false; return; }
      if (j !== cur) { e.preventDefault(); show(j); play(); }
    }));
    slides.forEach((s) => s.addEventListener("dragstart", (e) => e.preventDefault()));
    document.addEventListener("visibilitychange", () => (document.hidden ? clearInterval(timer) : play()));
    show(0); play();
  }

  /* ============================================================ étapes : la ligne se remplit */
  const steps = $("#steps");
  if (steps) {
    const lis = $$(".step", steps);
    const fill = raf(() => {
      lis.forEach((li) => li.classList.toggle("is-lit", li.getBoundingClientRect().top + 32 < innerHeight * .6));
    });
    addEventListener("scroll", fill, { passive: true }); addEventListener("resize", fill); fill();
  }

  /* ============================================================ compteurs */
  if (!reduce) $$("[data-count]").forEach((el) => {
    const end = Number(el.dataset.count);
    if (!end) return;
    const run = () => {
      const t0 = performance.now(), d = 1100;
      const tick = (t) => { const k = Math.min(1, (t - t0) / d); el.textContent = Math.round(end * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
    };
    if (io) new IntersectionObserver((es, o) => es.forEach((e) => { if (e.isIntersecting) { run(); o.disconnect(); } })).observe(el); else run();
  });

  /* ============================================================ offres qui apparaissent */
  const pop = $("#promoPop"), dataEl = $("#promoData");
  const busyPage = /\/(commander|commande|gestion|connexion|inscription)\//.test(location.pathname);
  if (pop && dataEl && !busyPage && store.get("hk-pop-off") !== "1") {
    let items = [];
    try { items = JSON.parse(dataEl.textContent); } catch (_) {}
    if (items.length) {
      let k = Math.floor(Math.random() * items.length), loop;
      const link = $(".promo-pop__link", pop);
      const show = () => {
        const it = items[k++ % items.length];
        link.href = it.url; $("img", link).src = it.img;
        $("strong", link).textContent = it.name; $(".promo-pop__txt > span", link).textContent = it.price;
        pop.classList.add("is-on");
        setTimeout(() => pop.classList.remove("is-on"), 6500);
      };
      setTimeout(() => { show(); loop = setInterval(show, 18000); }, welcome ? 9000 : 6000);
      $(".promo-pop__close", pop).addEventListener("click", () => { pop.classList.remove("is-on"); clearInterval(loop); store.set("hk-pop-off", "1"); });
    }
  }

  /* ============================================================ FAQ */
  $$(".faq__item").forEach((d) => {
    const body = $(".faq__body", d), sum = $("summary", d);
    sum.addEventListener("click", (e) => {
      if (reduce) return;
      e.preventDefault();
      if (d.open) {
        body.animate([{ height: body.offsetHeight + "px", opacity: 1 }, { height: "0px", opacity: 0 }], { duration: 320, easing: "cubic-bezier(.22,1,.36,1)" }).onfinish = () => (d.open = false);
      } else {
        d.open = true;
        body.animate([{ height: "0px", opacity: 0 }, { height: body.offsetHeight + "px", opacity: 1 }], { duration: 440, easing: "cubic-bezier(.22,1,.36,1)" });
      }
    });
  });

  /* ============================================================ choix de l'offre + barre d'achat mobile */
  const planForm = $("#planForm");
  if (planForm) {
    const radios = $$("input[name=plan]", planForm), priceEl = $("#orderPrice");
    const buybar = $("#buybar"), buyPrice = $("#buybarPrice"), orderBtn = $("#orderBtn");
    if (!radios.some((r) => r.checked) && radios[0]) radios[0].checked = true;
    const current = () => radios.find((x) => x.checked);
    const update = () => { const r = current(); const t = r ? `${r.dataset.price} FDJ` : ""; priceEl.textContent = t ? `· ${t}` : ""; buyPrice && (buyPrice.textContent = t); };
    radios.forEach((r) => r.addEventListener("change", update)); update();
    // couleurs (coques) : la photo, le nom et la vignette suivent le choix
    const colorRadios = $$("input[name=couleur]", planForm);
    const stageImgs = $$("#colorStage .cstage__img"), thumbs = $$(".cthumb");
    const colorName = $("#colorName"), stageName = $("#colorStageName"), stageDot = $("#colorStageDot"), backdrop = $("#productBackdrop");
    const pickColor = (id) => {
      const r = colorRadios.find((x) => x.value === String(id));
      if (!r) return;
      r.checked = true;
      stageImgs.forEach((im) => im.classList.toggle("is-on", im.dataset.color === r.value));
      thumbs.forEach((t) => t.classList.toggle("is-on", t.dataset.pick === r.value));
      if (colorName) colorName.textContent = r.dataset.name;
      if (stageName) { stageName.textContent = r.dataset.name; stageName.parentElement.classList.remove("is-pop"); void stageName.offsetWidth; stageName.parentElement.classList.add("is-pop"); }
      if (stageDot) stageDot.style.background = r.dataset.swatch;
      const img = stageImgs.find((im) => im.dataset.color === r.value);
      if (backdrop && img) backdrop.style.backgroundImage = `url('${img.currentSrc || img.src}')`;
    };
    colorRadios.forEach((r) => r.addEventListener("change", () => pickColor(r.value)));
    thumbs.forEach((t) => t.addEventListener("click", () => pickColor(t.dataset.pick)));
    // modèle d'iPhone (coques) : obligatoire avant de commander
    const model = $("#phoneModel"), modelBox = $("#modele"), modelError = $("#modelError");
    const modelOk = () => {
      if (!model || model.value) return true;
      modelError.hidden = false;
      modelBox.classList.remove("is-error"); void modelBox.offsetWidth; modelBox.classList.add("is-error");
      modelBox.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
      const firstCard = $(".mgrid.is-on .mcard", modelBox);
      setTimeout(() => (firstCard || model).focus({ preventScroll: true }), reduce ? 0 : 450);
      return false;
    };
    // sélecteur moderne : générations en onglets, modèles en cartes
    if (modelBox) {
      const gens = $$(".gen", modelBox), panels = $$(".mgrid", modelBox), cards = $$(".mcard", modelBox), picked = $("#modelPicked");
      gens.forEach((g) => g.addEventListener("click", () => {
        gens.forEach((x) => { x.classList.toggle("is-on", x === g); x.setAttribute("aria-selected", String(x === g)); });
        panels.forEach((pn) => { const on = pn.dataset.panel === g.dataset.gen; pn.hidden = !on; pn.classList.toggle("is-on", on); });
        g.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "nearest", inline: "center" });
      }));
      cards.forEach((c) => c.addEventListener("click", () => {
        model.value = c.dataset.model;
        cards.forEach((x) => { x.classList.toggle("is-on", x === c); x.setAttribute("aria-pressed", String(x === c)); });
        gens.forEach((g) => g.classList.toggle("has-pick", g.dataset.gen === c.parentElement.dataset.panel));
        if (picked) { picked.textContent = c.dataset.model; picked.classList.remove("is-pop"); void picked.offsetWidth; picked.classList.add("is-pop"); }
        modelError.hidden = true; modelBox.classList.remove("is-error"); modelBox.classList.add("is-set");
      }));
      if (modelBox.dataset.preselect && cards.length === 1) cards[0].click();
    }
    const target = () => {
      const r = current(); if (!r || !modelOk()) return null;
      const q = new URLSearchParams();
      const c = colorRadios.find((x) => x.checked);
      if (c) q.set("couleur", c.value);
      if (model) q.set("modele", model.value);
      const qs = q.toString();
      return r.dataset.url + (qs ? `?${qs}` : "");
    };
    planForm.addEventListener("submit", (e) => { e.preventDefault(); const u = target(); if (u) location.href = u; });

    // ajout au panier : l'image s'envole vers le panier, la pastille compte les articles
    const addBtn = $("#addBtn"), added = $("#added");
    const visible = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight && getComputedStyle(el).visibility !== "hidden"; };
    const flyToCart = () => {
      const src = $(".cstage__img.is-on") || $(".product__poster img");
      const dest = $$("[data-cart-count]").map((b) => b.parentElement).find(visible);
      if (!src || !dest || reduce) return;
      const a = src.getBoundingClientRect(), d = dest.getBoundingClientRect();
      const w = Math.min(a.width, 160), h = w * (a.height / a.width);
      const img = src.cloneNode(); img.removeAttribute("id"); img.className = "fly";
      Object.assign(img.style, { left: a.left + a.width / 2 - w / 2 + "px", top: a.top + a.height / 2 - h / 2 + "px", width: w + "px", height: h + "px" });
      document.body.appendChild(img);
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const dx = d.left + d.width / 2 - (a.left + a.width / 2), dy = d.top + d.height / 2 - (a.top + a.height / 2);
        img.style.transform = `translate(${dx}px, ${dy}px) scale(.12) rotate(-12deg)`; img.style.opacity = ".3";
      }));
      setTimeout(() => img.remove(), 900);
    };
    let addedTimer;
    const addToCart = async (btn) => {
      const r = current(); if (!r || !modelOk()) return;
      const fd = new FormData();
      fd.set("plan", r.value);
      const c = colorRadios.find((x) => x.checked); if (c) fd.set("couleur", c.value);
      if (model) fd.set("modele", model.value);
      const tok = $("input[name=csrfmiddlewaretoken]", planForm); if (tok) fd.set("csrfmiddlewaretoken", tok.value);
      btn.disabled = true;
      let data = {};
      try {
        const res = await fetch(window.HK.cartAddUrl, { method: "POST", body: fd, credentials: "same-origin", headers: { "X-Requested-With": "fetch" } });
        data = await res.json();
      } catch (_) { data = { ok: false, error: "Connexion impossible, réessayez." }; }
      btn.disabled = false;
      if (!data.ok) { alert(data.error || "Impossible d'ajouter ce produit."); return; }
      flyToCart();
      setTimeout(() => $$("[data-cart-count]").forEach((b) => {
        b.textContent = data.count; b.dataset.n = data.count;
        b.classList.remove("is-bump"); void b.offsetWidth; b.classList.add("is-bump");
      }), reduce ? 0 : 700);
      const label = $(".add-label", btn);
      btn.classList.add("is-added"); if (label) label.textContent = "Ajouté au panier ✓";
      setTimeout(() => { btn.classList.remove("is-added"); if (label) label.textContent = "Ajouter au panier"; }, 1800);
      if (added) {
        $("#addedName").textContent = data.name;
        added.classList.add("is-on"); clearTimeout(addedTimer);
        addedTimer = setTimeout(() => added.classList.remove("is-on"), 4200);
      }
    };
    if (addBtn) addBtn.addEventListener("click", () => addToCart(addBtn));
    if (buybar) {
      const bbBtn = $("#buybarBtn");
      bbBtn.addEventListener("click", () => (addBtn ? addToCart(bbBtn) : (target() && (location.href = target()))));
      const check = raf(() => {
        const r = orderBtn.getBoundingClientRect();
        const on = getComputedStyle(buybar).display !== "none" && !(r.top < innerHeight - 160 && r.bottom > 0);
        buybar.classList.toggle("is-on", on); buybar.setAttribute("aria-hidden", String(!on)); bbBtn.tabIndex = on ? 0 : -1;
        document.body.classList.toggle("has-buybar", on);
        if (on && tabbar) tabbar.classList.remove("is-hidden");
      });
      addEventListener("scroll", check, { passive: true }); addEventListener("resize", check); check();
    }
  }

  /* ============================================================ accueil : couleurs des coques */
  $$(".case").forEach((card) => {
    const imgs = $$(".case__img", card), sws = $$(".case__sw", card);
    const show = (i) => {
      imgs.forEach((im) => im.classList.toggle("is-on", im.dataset.color === String(i)));
      sws.forEach((b) => b.classList.toggle("is-on", b.dataset.show === String(i)));
    };
    sws.forEach((b) => {
      b.addEventListener("click", () => show(b.dataset.show));
      if (finePointer) b.addEventListener("mouseenter", () => show(b.dataset.show));
    });
  });

  /* ============================================================ copier */
  $$("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    const txt = b.dataset.copy.replace(/\s/g, ""), old = b.innerHTML;
    try { await navigator.clipboard.writeText(txt); b.textContent = "Copié !"; b.classList.add("is-done"); navigator.vibrate && navigator.vibrate(20); }
    catch (_) { b.textContent = txt; }
    setTimeout(() => { b.innerHTML = old; b.classList.remove("is-done"); }, 1800);
  }));

  /* ============================================================ dépôt de la capture */
  $$(".drop").forEach((drop) => {
    const input = $("input[type=file]", drop), prev = $(".drop__preview", drop);
    if (!input) return;
    const showFile = (f) => {
      if (!f || !f.type.startsWith("image/")) return;
      prev.src = URL.createObjectURL(f); prev.hidden = false;
      drop.classList.add("has-file"); drop.classList.remove("is-missing");
    };
    input.addEventListener("change", () => showFile(input.files[0]));
    ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("is-over"); }));
    ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, () => drop.classList.remove("is-over")));
    drop.addEventListener("drop", (e) => { e.preventDefault(); if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; showFile(input.files[0]); } });
  });
  const payForm = $("#payForm");
  payForm && payForm.addEventListener("submit", (e) => {
    const file = $("input[type=file]", payForm);
    if (file && !file.files.length) {
      e.preventDefault();
      const drop = file.closest(".drop");
      drop.classList.remove("is-missing"); void drop.offsetWidth; drop.classList.add("is-missing");
      drop.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
      return;
    }
    $("#submitOrder").classList.add("is-loading");
  });

  /* ============================================================ zoom HD */
  const lb = $("#lightbox");
  if (lb) {
    const img = $("img", lb), closeBtn = $(".lightbox__close", lb);
    let opener = null;
    const close = () => { lb.hidden = true; lb.classList.remove("is-zoomed"); document.body.style.overflow = ""; opener && opener.focus(); };
    $$("[data-zoom]").forEach((b) => b.addEventListener("click", () => {
      opener = b; img.src = b.dataset.zoom; img.alt = ($("img", b) || {}).alt || "";
      lb.hidden = false; document.body.style.overflow = "hidden"; closeBtn.focus();
    }));
    img.addEventListener("click", (e) => { e.stopPropagation(); lb.classList.toggle("is-zoomed"); });
    lb.addEventListener("click", (e) => e.target !== img && close());
    addEventListener("keydown", (e) => e.key === "Escape" && !lb.hidden && close());
  }


  /* ============================================================ choix du paiement : envoi de la commande */
  $$(".methods form").forEach((f) => f.addEventListener("submit", () => { const b = $(".method", f); b.classList.add("is-sending"); $(".method__sub", b).textContent = "Ouverture de WhatsApp…"; }));

  /* ============================================================ commande envoyée : ouverture automatique de WhatsApp */
  const waSend = $("#waSend");
  if (waSend) {
    const key = "hk-wa-" + waSend.dataset.ref;
    if (store.get(key)) {
      waSend.classList.add("is-gone"); // déjà ouvert une fois : pas de nouvelle redirection au retour
    } else {
      const open = () => { store.set(key, "1"); location.href = waSend.dataset.href; };
      const timer = setTimeout(open, 1600);
      $("#waStay").addEventListener("click", () => { clearTimeout(timer); store.set(key, "1"); waSend.classList.add("is-gone"); });
      $$(".done__wa").forEach((a) => a.addEventListener("click", () => { clearTimeout(timer); store.set(key, "1"); waSend.classList.add("is-gone"); }));
    }
  }

  /* ============================================================ confettis */
  const conf = $("#confetti");
  if (conf && !reduce) {
    const colors = ["#f6c445", "#2b59ff", "#070b1f", "#12b76a", "#a8c0ff"];
    for (let k = 0; k < 150; k++) {
      const c = document.createElement("i");
      c.style.cssText = `left:${Math.random() * 100}vw;background:${colors[k % colors.length]};--dx:${(Math.random() - .5) * 300}px;--r:${Math.random() * 900}deg;animation-duration:${2.5 + Math.random() * 2.5}s;animation-delay:${2.4 + Math.random() * .8}s`;
      conf.appendChild(c);
    }
    setTimeout(() => conf.remove(), 9000);
  }

  /* ============================================================ suivi en direct de la commande */
  const receipt = $("#receipt[data-status-url]");
  if (receipt && !["delivered", "rejected"].includes(receipt.dataset.status)) {
    const stampText = { pending: "Reçu", confirmed: "Payé", delivered: "Activé", rejected: "Refusé" };
    let tries = 0, t;
    const poll = async () => {
      if (document.hidden || tries++ > 120) return;
      try {
        const r = await fetch(receipt.dataset.statusUrl, { headers: { Accept: "application/json" }, cache: "no-store" });
        if (!r.ok) return;
        const d = await r.json();
        if (d.status === receipt.dataset.status) return;
        receipt.dataset.status = d.status;
        const label = $("#statusLabel");
        label.textContent = d.label; label.className = `status status--${d.status}`;
        $$(".track li", receipt).forEach((li) => li.classList.toggle("is-on", Number(li.dataset.step) <= d.step));
        if (d.note) { $("#statusNoteText").textContent = d.note; $("#statusNote").hidden = false; }
        const small = $("#statusLine small"); if (small && d.status !== "pending") small.remove();
        const stamp = $("#stamp");
        if (stamp) { stamp.textContent = stampText[d.status]; stamp.className = `stamp stamp--${d.status}`; void stamp.offsetWidth; stamp.classList.add("is-new"); }
        navigator.vibrate && navigator.vibrate([30, 40, 30]);
        if (d.status === "delivered" || d.status === "rejected") clearInterval(t);
      } catch (_) {}
    };
    t = setInterval(poll, 20000);
    document.addEventListener("visibilitychange", () => !document.hidden && poll());
  }

  /* ============================================================ gestion : nouvelles commandes */
  if (window.HK && HK.pulseUrl) {
    const badges = $$("[data-pulse]"), baseTitle = document.title;
    let latest = Number(store.get("hk-latest") || 0);
    const pulse = async () => {
      try {
        const r = await fetch(HK.pulseUrl, { cache: "no-store" });
        if (!r.ok) return;
        const d = await r.json();
        badges.forEach((b) => { b.hidden = !d.pending; b.textContent = d.pending; });
        document.title = d.pending ? `(${d.pending}) ${baseTitle}` : baseTitle;
        if (latest && d.latest > latest && "Notification" in window && Notification.permission === "granted") {
          new Notification("Nouvelle commande Hakimi Shop", { body: `${d.pending} commande(s) à vérifier`, icon: "/static/img/icon-192.png" });
        }
        latest = d.latest; store.set("hk-latest", String(latest));
      } catch (_) {}
    };
    pulse(); setInterval(pulse, 30000);
    if (location.pathname.startsWith("/gestion") && "Notification" in window && Notification.permission === "default") {
      addEventListener("click", () => Notification.requestPermission(), { once: true });
    }
  }
})();
