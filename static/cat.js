// Ink, the library cat. Real libraries often keep a cat; this one walks along the bottom of the
// screen now and then, sits down, and sometimes says one useful thing about the page you're on.
// House rules so he never gets annoying:
//   - he comes out only after you've been on a page for a while, never right away;
//   - at most one tip per page and four a day, and he never repeats a tip;
//   - tap him and he purrs; "not now" sends him away for the day; "hide the cat" for good;
//   - with calm motion on he doesn't walk, he just sits.
(function() {
    function get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v === null ? d : v; } catch (e) { return d; } }
    function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
    if (get("cat-hidden", false)) return;

    const today = new Date().toDateString();
    const state = get("cat", {});
    if (state.day !== today) { state.day = today; state.tipsToday = 0; state.away = false; }
    if (state.away) return;
    state.seen = state.seen || [];

    const path = location.pathname;
    const hour = new Date().getHours();
    const calm = document.documentElement.classList.contains("a11y-calm") ||
        (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);

    // ---------- what he might say, depending on the page ----------
    const tips = [];
    function tip(id, when, text) { if (when) tips.push({id: id, text: text}); }
    tip("night-shelf", hour < 5, "It's after midnight. The secret shelf on the home page is open until five.");
    tip("home-picks", path === "/", "Tonight's picks change at midnight. Every night, eight different books.");
    tip("home-blind", path === "/", "Can't choose? A blind date with a book shows only three hints and a melody.");
    tip("book-melody", path.indexOf("/book/") === 0, "Every cover has a melody. Press \"hear its melody\".");
    tip("book-feel", path.indexOf("/book/") === 0, "Finished it? Scroll down and tell me how it made you feel.");
    tip("book-gift", path.indexOf("/book/") === 0, "You can give this book to a friend, with a few words on the first page.");
    tip("read-word", path.indexOf("/read/") === 0, "An old word you don't know? Select it, and I'll tell you what it means.");
    tip("read-line", path.indexOf("/read/") === 0, "Select a whole line you love to turn it into a little card.");
    tip("read-listen", path.indexOf("/read/") === 0, "Tired eyes? Press \"listen\" and the page is read to you.");
    tip("read-margin", path.indexOf("/read/") === 0, "See the small circles next to the paragraphs? People leave notes there.");
    tip("colors-photo", path === "/colors", "Take a photo of your sweater, then tap it. I'll find a book in that color.");
    tip("colors-mix", path === "/colors", "Mix two colors: midnight and sunset make very good books.");
    tip("shelf-card", path === "/shelf", "Get a library card, and your shelf follows you to any phone.");
    tip("shelf-habit", path === "/shelf", "Ten minutes a day is enough. Look at your reading calendar below.");
    tip("daily-machine", path === "/daily" || path === "/research", "The machine only sees colors. Can you beat it today?");
    tip("short-bus", path === "/short", "These stories fit a bus ride. Look at the little clocks.");
    tip("little-library", path === "/little-library", "Leave a slip for a stranger. Someone will pull it out one night.");
    const fresh = tips.filter(function(t) { return state.seen.indexOf(t.id) === -1; });
    const say = state.tipsToday < 4 ? fresh[Math.floor(Math.random() * fresh.length)] : null;
    const pets = ["prrr…", "mrrp.", "*slow blink*", "prrrrr", "(he sniffs your hand)"];

    // ---------- the cat ----------
    const svg = '<svg viewBox="0 0 64 48" aria-hidden="true">' +
        '<path class="cat-tail" d="M50 34 C60 32 62 22 58 14" fill="none" stroke="#14121c" stroke-width="4" stroke-linecap="round"/>' +
        '<ellipse cx="36" cy="34" rx="16" ry="10" fill="#14121c"/>' +
        '<g class="cat-legs" fill="#14121c"><rect x="24" y="38" width="4" height="9" rx="2"/><rect x="31" y="38" width="4" height="9" rx="2"/>' +
        '<rect x="40" y="38" width="4" height="9" rx="2"/><rect x="46" y="38" width="4" height="9" rx="2"/></g>' +
        '<circle cx="18" cy="24" r="11" fill="#14121c"/>' +
        '<path d="M9 18 L10 7 L17 14 Z M27 18 L26 7 L19 14 Z" fill="#14121c"/>' +
        '<path d="M11 16 L11.5 10 L15 14 Z M25 16 L24.5 10 L21 14 Z" fill="#3a2f4a"/>' +
        '<g class="cat-eyes"><ellipse cx="14" cy="23" rx="2.4" ry="3" fill="#ffd98a"/><ellipse cx="22" cy="23" rx="2.4" ry="3" fill="#ffd98a"/>' +
        '<ellipse cx="14" cy="23" rx="0.9" ry="2.4" fill="#14121c"/><ellipse cx="22" cy="23" rx="0.9" ry="2.4" fill="#14121c"/></g>' +
        '<path d="M17 27.5 L19 27.5 L18 28.8 Z" fill="#e8a0b8"/>' +
        '</svg>';

    function make() {
        const cat = document.createElement("div");
        cat.className = "cat" + (calm ? " calm" : "");
        cat.innerHTML = '<button type="button" class="cat-body" aria-label="Ink, the library cat. Tap to pet him.">' + svg + '</button>' +
            '<div class="cat-bubble" role="status" aria-live="polite" hidden><p></p>' +
            '<div class="cat-actions"><button type="button" data-act="ok">thanks</button>' +
            '<button type="button" data-act="away">not now</button><button type="button" data-act="hide">hide the cat</button></div></div>';
        document.body.appendChild(cat);
        return cat;
    }

    function speak(cat, text, withActions) {
        const bubble = cat.querySelector(".cat-bubble");
        bubble.querySelector("p").textContent = text;
        bubble.querySelector(".cat-actions").hidden = !withActions;
        bubble.hidden = false;
        clearTimeout(cat._quiet);
        cat._quiet = setTimeout(function() { bubble.hidden = true; }, withActions ? 14000 : 2500);
    }

    function leave(cat, forGood) {
        cat.classList.add("leaving");
        cat.querySelector(".cat-bubble").hidden = true;
        setTimeout(function() { cat.remove(); }, calm ? 0 : 1600);
        if (forGood) put("cat-hidden", true);
    }

    function appear() {
        if (document.hidden) { setTimeout(appear, 5000); return; }
        const cat = make();
        // he walks in from the right and sits down somewhere near the left
        requestAnimationFrame(function() { cat.classList.add("in"); });
        setTimeout(function() {
            cat.classList.add("sitting");
            if (say) {
                speak(cat, say.text, true);
                state.seen.push(say.id); state.tipsToday += 1; put("cat", state);
            }
        }, calm ? 300 : 3200);

        cat.querySelector(".cat-body").addEventListener("click", function() {
            speak(cat, pets[Math.floor(Math.random() * pets.length)], false);
            cat.classList.remove("purr"); void cat.offsetWidth; cat.classList.add("purr");
        });
        cat.querySelector(".cat-actions").addEventListener("click", function(e) {
            const act = e.target.dataset.act;
            if (act === "ok") cat.querySelector(".cat-bubble").hidden = true;
            if (act === "away") { state.away = true; put("cat", state); leave(cat, false); }
            if (act === "hide") leave(cat, true);
        });
        // without a tip he just passes by and goes on his way after a while
        if (!say) setTimeout(function() { if (cat.isConnected) leave(cat, false); }, 22000);
    }

    // not right away: give people time to look at the page first
    const wait = (path.indexOf("/read/") === 0 ? 45 : 18) * 1000 + Math.random() * 8000;
    // and not on every page when there's nothing to say: then only one visit in three
    if (say || Math.random() < 0.33) setTimeout(appear, wait);

    window.libraryCat = {show: function() { put("cat-hidden", false); state.away = false; put("cat", state); location.reload(); }};
})();
