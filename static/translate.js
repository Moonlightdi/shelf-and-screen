// The library in your language. The site is written in English; when a reader picks another language,
// every text on the page (menus, buttons, book descriptions and the books themselves) is sent to
// /api/translate and replaced in place. Translations are kept by the server for everyone and in this
// browser, so a page you've seen once switches language instantly. Things marked translate="no" stay.
(function() {
    let lang = "en";
    try { lang = localStorage.getItem("lang") || "en"; } catch (e) {}
    window.siteLanguage = lang;

    // ---------- the language menu ----------
    document.querySelectorAll("[data-lang]").forEach(function(a) {
        if (a.dataset.lang === lang) a.setAttribute("aria-current", "true");
        a.addEventListener("click", function(e) {
            e.preventDefault();
            try { localStorage.setItem("lang", a.dataset.lang); } catch (err) {}
            location.reload();
        });
    });
    const picker = document.querySelector(".lang-pick");
    document.addEventListener("click", function(e) { if (picker && picker.open && !picker.contains(e.target)) picker.open = false; });
    const shown = document.querySelector("[data-lang-now]");
    if (shown) shown.textContent = lang === "en" ? "EN" : lang.slice(0, 2).toUpperCase();

    const root = document.documentElement;
    if (lang === "en") { root.classList.remove("translating"); return; }

    // ---------- what to translate ----------
    const SKIP = "script, style, noscript, textarea, code, svg, [translate='no'], .notranslate";
    const ATTRS = ["placeholder", "aria-label", "title"];
    const seen = new WeakMap();   // text node -> the translation we put there (so we don't translate twice)
    const seenAttrs = new WeakMap();   // element -> {attribute: the translation we put there}
    const memoryKey = "translations-" + lang;
    let memory = {};
    try { memory = JSON.parse(localStorage.getItem(memoryKey)) || {}; } catch (e) {}

    function worth(text) { return /[A-Za-z]{2}/.test(text); }
    function clean(text) { return text.replace(/\s+/g, " ").trim(); }

    function collect(start, items) {
        if (start.nodeType === 3) {
            const parent = start.parentElement;
            if (parent && !parent.closest(SKIP) && seen.get(start) !== start.nodeValue && worth(start.nodeValue))
                items.push({node: start, source: clean(start.nodeValue)});
            return;
        }
        if (start.nodeType !== 1 || start.closest(SKIP)) return;
        const walker = document.createTreeWalker(start, NodeFilter.SHOW_TEXT);
        while (walker.nextNode()) collect(walker.currentNode, items);
        [start].concat(Array.from(start.querySelectorAll("[placeholder], [aria-label], [title]"))).forEach(function(el) {
            if (el.closest(SKIP)) return;
            ATTRS.forEach(function(attr) {
                const value = el.getAttribute(attr);
                if (value && worth(value) && (seenAttrs.get(el) || {})[attr] !== value)
                    items.push({el: el, attr: attr, source: clean(value)});
            });
        });
    }

    function apply(item, text) {
        if (item.node) {
            const v = item.node.nodeValue;
            const lead = v.match(/^\s*/)[0], trail = v.match(/\s*$/)[0];
            item.node.nodeValue = lead + text + trail;
            seen.set(item.node, item.node.nodeValue);
        } else {
            const mine = seenAttrs.get(item.el) || {};
            mine[item.attr] = text; seenAttrs.set(item.el, mine);
            item.el.setAttribute(item.attr, text);
        }
    }

    function remember() {
        try {
            let s = JSON.stringify(memory);
            if (s.length > 1500000) { memory = {}; s = "{}"; }   // don't fill the browser up
            localStorage.setItem(memoryKey, s);
        } catch (e) {}
    }

    // send what we don't know yet in parcels the server accepts
    function ask(sources) {
        const parcels = [];
        let parcel = [], size = 0;
        sources.forEach(function(s) {
            if (parcel.length && (parcel.length >= 120 || size + s.length > 30000)) { parcels.push(parcel); parcel = []; size = 0; }
            parcel.push(s.slice(0, 5000)); size += s.length;
        });
        if (parcel.length) parcels.push(parcel);
        return Promise.all(parcels.map(function(texts) {
            return fetch("/api/translate", {method: "POST", headers: {"Content-Type": "application/json"},
                body: JSON.stringify({lang: lang, texts: texts})})
                .then(function(r) { return r.ok ? r.json() : {texts: []}; })
                .then(function(d) { texts.forEach(function(t, i) { if (d.texts && d.texts[i]) memory[t] = d.texts[i]; }); })
                .catch(function() {});
        }));
    }

    // what is on the screen right now (or just below it): translated first, so the page opens quickly
    function onScreen(item) {
        const el = item.node ? item.node.parentElement : item.el;
        if (!el || !el.getClientRects().length) return false;
        const r = el.getBoundingClientRect();
        return r.bottom > -50 && r.top < innerHeight + 300;
    }

    function translate(starts, only) {
        let items = [];
        starts.forEach(function(s) { if (s.isConnected) collect(s, items); });
        if (only) items = items.filter(only);
        if (!items.length) return Promise.resolve();
        items.forEach(function(item) { if (memory[item.source]) apply(item, memory[item.source]); });
        const unknown = Array.from(new Set(items.filter(function(i) { return !memory[i.source]; }).map(function(i) { return i.source; })));
        if (!unknown.length) return Promise.resolve();
        return ask(unknown).then(function() {
            items.forEach(function(item) { if (memory[item.source] && item.source !== memory[item.source]) apply(item, memory[item.source]); });
            remember();
        });
    }

    root.lang = lang;
    function ready() {
        // first only the words you can see: the page appears as soon as they arrive (never later than
        // two and a half seconds), then the rest of the page is translated quietly while you read
        const first = translate([document.body], onScreen);
        const done = function() { root.classList.remove("translating"); };
        first.then(function() { done(); return translate([document.body]); });
        setTimeout(done, 2500);

        // later changes: modals, the cat, notes, new results
        let pending = [], timer = null;
        new MutationObserver(function(changes) {
            changes.forEach(function(c) {
                if (c.type === "characterData") { if (seen.get(c.target) !== c.target.nodeValue) pending.push(c.target); }
                else if (c.type === "attributes") pending.push(c.target);
                else c.addedNodes.forEach(function(n) { pending.push(n); });
            });
            clearTimeout(timer);
            timer = setTimeout(function() { const batch = pending; pending = []; translate(batch); }, 120);
        }).observe(document.body, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS});
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready); else ready();
})();
