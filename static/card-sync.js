// Library card sync: keeps the shelf, bookmarks and game results of this browser
// in step with the reader's card on the server, so they follow them to any device.
(function() {
    const CARD_KEY = "library-card";
    // what travels with the card (reading theme and text size stay per device)
    const SYNCED = /^(shelf|reading:.+|drawer-\d+|daily-streak|firstLinesBest|sky-name)$/;

    function get(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
    function put(key, value) { try { localStorage.setItem(key, value); } catch (e) {} }
    function parse(text) { try { return JSON.parse(text); } catch (e) { return text; } }

    function snapshot() {
        const data = {};
        try {
            for (let i = 0; i < localStorage.length; i++) {
                const key = localStorage.key(i);
                if (SYNCED.test(key)) data[key] = localStorage.getItem(key);
            }
        } catch (e) {}
        return data;
    }

    // Two devices may both have changed things: keep the best of both, never lose a book
    function merge(key, mine, theirs) {
        if (mine === null || mine === undefined) return theirs;
        if (theirs === null || theirs === undefined) return mine;
        const a = parse(mine), b = parse(theirs);
        if (key === "shelf" && Array.isArray(a) && Array.isArray(b)) {
            const ids = new Set(a.map(function(x) { return x && x.id; }));
            return JSON.stringify(a.concat(b.filter(function(x) { return x && !ids.has(x.id); })));
        }
        if (key === "reading:progress" && a && b && typeof a === "object" && typeof b === "object") {
            const out = Object.assign({}, b, a);
            Object.keys(b).forEach(function(id) {
                if (a[id] && b[id] && (b[id].page || 0) > (a[id].page || 0)) out[id] = b[id];
            });
            return JSON.stringify(out);
        }
        if (key === "reading:days" && a && b && typeof a === "object" && typeof b === "object") {
            // minutes read per day: on each day keep the bigger number
            const out = Object.assign({}, b, a);
            Object.keys(b).forEach(function(day) { out[day] = Math.max(a[day] || 0, b[day] || 0); });
            return JSON.stringify(out);
        }
        if (key === "daily-streak" && a && b) return (b.last || 0) > (a.last || 0) ? theirs : mine;
        if (typeof a === "number" && typeof b === "number") return String(Math.max(a, b));
        return mine;
    }

    let lastSent = "";
    let busy = false;

    function code() { return get(CARD_KEY); }

    function send(keepalive) {
        const c = code();
        if (!c) return Promise.resolve(null);
        const body = JSON.stringify({data: snapshot()});
        if (body === lastSent) return Promise.resolve(null);
        lastSent = body;
        return fetch("/api/card/" + encodeURIComponent(c), {
            method: "PUT", headers: {"Content-Type": "application/json"}, body: body, keepalive: !!keepalive
        }).then(function(r) {
            if (r.ok) put("library-card-saved", new Date().toISOString());
            return r.ok;
        }).catch(function() { lastSent = ""; return false; });
    }

    // fetch the card, mix it into this browser, then send the mix back
    function sync() {
        const c = code();
        if (!c || busy) return Promise.resolve(null);
        busy = true;
        return fetch("/api/card/" + encodeURIComponent(c)).then(function(r) {
            if (r.status === 404) return null;
            return r.ok ? r.json() : null;
        }).then(function(card) {
            if (card && card.data) {
                Object.keys(card.data).forEach(function(key) {
                    if (!SYNCED.test(key)) return;
                    const merged = merge(key, get(key), card.data[key]);
                    if (merged !== null && merged !== undefined) put(key, merged);
                });
                if (card.created) put("library-card-since", card.created);
            }
            busy = false;
            return send();
        }).catch(function() { busy = false; return null; });
    }

    function create() {
        return fetch("/api/card", {
            method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({data: snapshot()})
        }).then(function(r) { return r.json(); }).then(function(card) {
            if (card.code) {
                put(CARD_KEY, card.code);
                put("library-card-since", card.created);
                lastSent = JSON.stringify({data: snapshot()});
            }
            return card;
        });
    }

    function open(number) {
        return fetch("/api/card/" + encodeURIComponent(number)).then(function(r) {
            return r.json().then(function(card) { return {status: r.status, card: card}; });
        }).then(function(result) {
            if (result.status !== 200) return result;
            put(CARD_KEY, result.card.code);
            return sync().then(function() { return result; });
        });
    }

    function forget() {
        try { localStorage.removeItem(CARD_KEY); localStorage.removeItem("library-card-since"); localStorage.removeItem("library-card-saved"); } catch (e) {}
    }

    window.libraryCard = {code: code, sync: sync, send: send, create: create, open: open, forget: forget};

    if (code()) {
        sync();
        setInterval(function() { send(); }, 20000);
        document.addEventListener("visibilitychange", function() { if (document.visibilityState === "hidden") send(true); });
    }
})();
