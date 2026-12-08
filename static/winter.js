// The New Year season at the night library (December 1 – January 10, by the reader's own calendar):
// a string of warm lights under the header, quiet snow, and a countdown to midnight on December 31.
(function() {
    const params = new URLSearchParams(location.search);
    const now = new Date();
    const m = now.getMonth(), d = now.getDate();
    const winter = params.get("season") === "winter" || m === 11 || (m === 0 && d <= 10);
    if (!winter) return;

    const root = document.documentElement;
    root.classList.add("winter");
    // the first three days of January: the library says happy New Year
    const newYear = params.get("season") === "newyear" || (m === 0 && d <= 3);
    if (newYear) root.classList.add("new-year");

    function get(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
    function put(key, value) { try { localStorage.setItem(key, value); } catch (e) {} }
    const quiet = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

    // ---------- the garland ----------
    function garland() {
        const top = document.getElementById("top");
        if (!top || top.querySelector(".garland")) return;
        const wrap = document.createElement("div");
        wrap.className = "garland";
        wrap.setAttribute("aria-hidden", "true");
        const count = window.innerWidth < 700 ? 13 : 30;
        const colors = ["#ffcf6b", "#ff8a7a", "#fff1c4", "#9fe0b5", "#ffb86b", "#f6a6c8"];
        let svg = '<svg viewBox="0 0 1000 40" preserveAspectRatio="none"><path d="M0 4 ';
        for (let i = 0; i < count; i++) {
            const x1 = (i + 0.5) * 1000 / count, x2 = (i + 1) * 1000 / count;
            svg += "Q " + x1.toFixed(1) + " 26 " + x2.toFixed(1) + " 4 ";
        }
        svg += '" fill="none" stroke="rgba(244,236,216,0.35)" stroke-width="1.4" vector-effect="non-scaling-stroke"/></svg>';
        wrap.innerHTML = svg;
        for (let i = 0; i < count; i++) {
            const bulb = document.createElement("i");
            bulb.style.left = ((i + 0.5) * 100 / count) + "%";
            bulb.style.setProperty("--c", colors[i % colors.length]);
            bulb.style.animationDelay = (-(i * 0.37) % 3).toFixed(2) + "s";
            wrap.appendChild(bulb);
        }
        top.appendChild(wrap);
    }

    // ---------- the snow ----------
    let canvas, ctx, flakes = [], running = false, last = 0;
    function makeFlake(fromTop) {
        const big = Math.random() < 0.12;
        return {
            x: Math.random() * canvas.width,
            y: fromTop ? -10 : Math.random() * canvas.height,
            r: (big ? 2.2 + Math.random() * 1.6 : 0.8 + Math.random() * 1.4) * devicePixelRatio,
            speed: (big ? 22 : 12 + Math.random() * 16) * devicePixelRatio,
            sway: 0.6 + Math.random() * 1.4,
            phase: Math.random() * 6.28,
            alpha: 0.35 + Math.random() * 0.55
        };
    }
    function resize() {
        canvas.width = innerWidth * devicePixelRatio;
        canvas.height = innerHeight * devicePixelRatio;
    }
    function frame(t) {
        if (!running) return;
        const dt = Math.min(0.05, (t - (last || t)) / 1000);
        last = t;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = "#fffaf0";   // resizing the canvas forgets the color, so set it every frame
        for (const f of flakes) {
            f.y += f.speed * dt;
            f.phase += dt * f.sway;
            const x = f.x + Math.sin(f.phase) * 12 * devicePixelRatio;
            if (f.y > canvas.height + 10) Object.assign(f, makeFlake(true));
            ctx.globalAlpha = f.alpha;
            ctx.beginPath(); ctx.arc(x, f.y, f.r, 0, 6.283); ctx.fill();
        }
        requestAnimationFrame(frame);
    }
    function startSnow() {
        if (quiet || get("snow") === "off" || running || root.classList.contains("a11y-calm")) return;
        if (!canvas) {
            canvas = document.createElement("canvas");
            canvas.className = "snow";
            canvas.setAttribute("aria-hidden", "true");
            document.body.appendChild(canvas);
            ctx = canvas.getContext("2d");
            resize();
            addEventListener("resize", resize);
            const n = innerWidth < 700 ? 40 : 90;
            for (let i = 0; i < n; i++) flakes.push(makeFlake(false));
        }
        canvas.hidden = false;
        running = true; last = 0;
        requestAnimationFrame(frame);
    }
    function stopSnow() {
        running = false;
        if (canvas) { ctx.clearRect(0, 0, canvas.width, canvas.height); canvas.hidden = true; }
    }
    document.addEventListener("visibilitychange", function() {
        if (document.hidden) running = false; else if (canvas && !canvas.hidden) startSnow();
    });

    // a small switch in the footer: the snow is lovely, but some people read better without it
    function snowSwitch() {
        const footer = document.querySelector("footer");
        if (!footer || quiet) return;
        const btn = document.createElement("button");
        btn.className = "snow-switch";
        btn.type = "button";
        const label = function() { btn.textContent = get("snow") === "off" ? "let it snow" : "stop the snow"; };
        label();
        btn.addEventListener("click", function() {
            if (get("snow") === "off") { put("snow", "on"); startSnow(); } else { put("snow", "off"); stopSnow(); }
            label();
        });
        footer.appendChild(document.createElement("br"));
        footer.appendChild(btn);
    }

    // ---------- the countdown to midnight on December 31 ----------
    function countdown() {
        const box = document.getElementById("ny-count");
        if (!box) return;
        const year = m === 11 ? now.getFullYear() + 1 : now.getFullYear();
        const midnight = new Date(year, 0, 1);
        const nights = Math.ceil((midnight - now) / 86400000);
        const title = document.getElementById("ny-title");
        if (nights > 1) {
            box.textContent = nights;
            document.getElementById("ny-unit").textContent = "nights until " + year;
        } else if (nights === 1) {
            box.textContent = "1";
            document.getElementById("ny-unit").textContent = "night left. Tonight is the night!";
        } else {
            box.textContent = year;
            document.getElementById("ny-unit").textContent = "has begun. Happy New Year!";
            if (title) title.textContent = "The first nights of " + year;
        }
    }

    function ready() {
        garland();
        startSnow();
        snowSwitch();
        countdown();
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready);
    else ready();
})();
