// Sounds to read by: rain on the window, a fireplace, the sea, crickets on a summer night and an old
// clock. Nothing is downloaded: every sound is made right here in the browser, sample by sample, on the
// browser's own audio thread (static/ambience-worklet.js). Page timers are slowed down when a tab is in
// the background, but the audio thread isn't, so the sound never stutters or stops, and since nothing
// is a recording, it never loops. Very old browsers without AudioWorklet get the older version below.
//
// The sounds never stop when you move around the site. A normal link would reload the page and cut
// the sound, so while sounds are on, the first link you click opens the site inside a full-screen frame
// and the sound keeps playing in the page around it. You don't see the frame: the address bar, the
// title and the back button all follow the page you're on.
(function() {
    const SOUNDS = ["rain", "fire", "sea", "night", "clock"];
    const MIXES = {
        "rainy night": {rain: 0.7, clock: 0.35},
        "by the fire": {fire: 0.75, rain: 0.25},
        "seaside": {sea: 0.75, night: 0.2},
        "summer night": {night: 0.6, fire: 0.2},
    };
    const Audio = window.AudioContext || window.webkitAudioContext;

    // inside the frame, the page around us plays the sounds
    let outer = null;
    try { if (window.top !== window && window.top.ambience) outer = window.top.ambience; } catch (e) {}

    // ================= the sound engine (only in the outermost page) =================
    function makeEngine() {
        let mix = {};
        try { mix = JSON.parse(localStorage.getItem("ambience")) || {}; } catch (e) {}
        let ctx = null, master = null, white = null, brown = null;
        let worklet = null, workletReady = null, useWorklet = false;
        const voices = {}, listeners = [];

        function noiseBuffer(kind) {
            const length = ctx.sampleRate * 4, buffer = ctx.createBuffer(1, length, ctx.sampleRate), data = buffer.getChannelData(0);
            let last = 0;
            for (let i = 0; i < length; i++) {
                const w = Math.random() * 2 - 1;
                if (kind === "brown") { last = (last + 0.02 * w) / 1.02; data[i] = last * 3.5; } else data[i] = w;
            }
            return buffer;
        }
        function loop(buffer) {
            const s = ctx.createBufferSource();
            s.buffer = buffer; s.loop = true;
            s.start(0, Math.random() * buffer.duration);
            return s;
        }
        function filter(type, frequency, q) {
            const f = ctx.createBiquadFilter();
            f.type = type; f.frequency.value = frequency; if (q) f.Q.value = q;
            return f;
        }
        function amp(value) { const g = ctx.createGain(); g.gain.value = value; return g; }
        function chain() { for (let i = 0; i < arguments.length - 1; i++) arguments[i].connect(arguments[i + 1]); return arguments[arguments.length - 1]; }
        // a tiny burst of noise: a raindrop, a crackle, a tick
        function burst(out, when, length, frequency, volume, type) {
            const s = ctx.createBufferSource(); s.buffer = white;
            const g = amp(0);
            g.gain.setValueAtTime(volume, when); g.gain.exponentialRampToValueAtTime(0.0001, when + length);
            chain(s, filter(type || "bandpass", frequency, 1.2), g, out); s.start(when, Math.random() * 3, length + 0.02);
        }
        // keep scheduling a little ahead of time while the sound plays
        function every(fn) {
            let ahead = ctx.currentTime + 0.05;
            const timer = setInterval(function() { while (ahead < ctx.currentTime + 0.4) ahead = fn(ahead); }, 100);
            return function() { clearInterval(timer); };
        }

        const MAKE = {
            rain: function(out) {
                const hiss = chain(loop(white), filter("lowpass", 1400, 0.4), amp(0.32), out);
                const patter = chain(loop(white), filter("bandpass", 3200, 0.7), amp(0.06), out);
                const stop = every(function(t) {
                    burst(out, t, 0.012 + Math.random() * 0.02, 1800 + Math.random() * 4000, 0.04 + Math.random() * 0.12);
                    return t + 0.015 + Math.random() * 0.09;
                });
                return function() { stop(); hiss.disconnect(); patter.disconnect(); };
            },
            fire: function(out) {
                const roar = amp(0.5);
                chain(loop(brown), filter("lowpass", 420, 0.6), roar, out);
                const stop = every(function(t) {
                    roar.gain.setTargetAtTime(0.35 + Math.random() * 0.3, t, 0.3);
                    const pops = Math.random() < 0.15 ? 3 + Math.floor(Math.random() * 5) : 1;
                    for (let i = 0; i < pops; i++)
                        burst(out, t + i * (0.01 + Math.random() * 0.04), 0.004 + Math.random() * 0.01, 1500 + Math.random() * 5000, 0.15 + Math.random() * 0.45, "highpass");
                    return t + 0.06 + Math.random() * 0.5;
                });
                return function() { stop(); roar.disconnect(); };
            },
            sea: function(out) {
                const swell = amp(0.05), tone = filter("lowpass", 400, 0.5);
                chain(loop(brown), tone, swell, out);
                chain(loop(white), filter("lowpass", 900), amp(0.03), swell);
                const stop = every(function(t) {
                    const rise = 2.5 + Math.random() * 2, fall = 4 + Math.random() * 3, peak = 0.5 + Math.random() * 0.35;
                    swell.gain.setTargetAtTime(peak, t, rise / 3);
                    swell.gain.setTargetAtTime(0.06, t + rise, fall / 3);
                    tone.frequency.setTargetAtTime(1300, t, rise / 3);
                    tone.frequency.setTargetAtTime(380, t + rise, fall / 3);
                    return t + rise + fall;
                });
                return function() { stop(); swell.disconnect(); };
            },
            night: function(out) {
                const wind = chain(loop(brown), filter("lowpass", 260), amp(0.25), out);
                function cricket(pitch, pan) {
                    const p = ctx.createStereoPanner ? ctx.createStereoPanner() : amp(1);
                    if (p.pan) p.pan.value = pan;
                    p.connect(out);
                    return every(function(t) {
                        const pulses = 3 + Math.floor(Math.random() * 2);
                        for (let i = 0; i < pulses; i++) {
                            const o = ctx.createOscillator(), g = amp(0), at = t + i * 0.045;
                            o.frequency.value = pitch;
                            g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(0.06, at + 0.008); g.gain.linearRampToValueAtTime(0, at + 0.03);
                            chain(o, g, p); o.start(at); o.stop(at + 0.04);
                        }
                        return t + 0.55 + Math.random() * 0.6;
                    });
                }
                const a = cricket(4300, -0.6), b = cricket(4750, 0.5);
                return function() { a(); b(); wind.disconnect(); };
            },
            clock: function(out) {
                let tock = false;
                return every(function(t) {
                    burst(out, t, 0.03, tock ? 1700 : 2300, 0.5);
                    const o = ctx.createOscillator(), g = amp(0);
                    o.frequency.value = tock ? 900 : 1200;
                    g.gain.setValueAtTime(0.05, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05);
                    chain(o, g, out); o.start(t); o.stop(t + 0.06);
                    tock = !tock;
                    return t + 1;
                });
            },
        };

        function wake() {
            if (!ctx) {
                ctx = new Audio();
                master = amp(0.9); master.connect(ctx.destination);
                useWorklet = !!(ctx.audioWorklet && window.AudioWorkletNode);
                if (useWorklet) {
                    workletReady = ctx.audioWorklet.addModule("/static/ambience-worklet.js").then(function() {
                        worklet = new AudioWorkletNode(ctx, "ambience", {numberOfInputs: 0, outputChannelCount: [2]});
                        worklet.connect(master);
                        SOUNDS.forEach(function(n) { worklet.port.postMessage({name: n, volume: mix[n] || 0}); });
                    }).catch(function() {
                        useWorklet = false;
                        white = noiseBuffer("white"); brown = noiseBuffer("brown");
                        SOUNDS.forEach(apply);
                    });
                } else {
                    white = noiseBuffer("white"); brown = noiseBuffer("brown");
                }
            }
            if (ctx.state === "suspended") ctx.resume();
            master.gain.cancelScheduledValues(ctx.currentTime);
            master.gain.setTargetAtTime(0.9, ctx.currentTime, 0.2);
        }

        function apply(name) {
            const volume = mix[name] || 0;
            if (useWorklet) { if (worklet) worklet.port.postMessage({name: name, volume: volume}); return; }
            if (!white) return;
            let v = voices[name];
            if (volume > 0 && !v) {
                const g = amp(0); g.connect(master);
                v = voices[name] = {gain: g, stop: MAKE[name](g)};
            }
            if (!v) return;
            v.gain.gain.setTargetAtTime(volume * volume, ctx.currentTime, 0.4);
            if (volume === 0) {
                delete voices[name];
                setTimeout(function() { v.stop(); v.gain.disconnect(); }, 2500);
            }
        }

        return {
            mix: function() { return Object.assign({}, mix); },
            playing: function() { return Object.keys(mix).length > 0; },
            running: function() { return !!ctx && ctx.state === "running"; },
            mode: function() { return useWorklet ? (worklet ? "worklet" : "loading") : (ctx ? "nodes" : "off"); },
            // call from a tap or a key press: browsers only allow sound after you touch the page
            set: function(name, volume) {
                volume = Math.max(0, Math.min(1, volume));
                if (volume > 0) mix[name] = volume; else delete mix[name];
                try { localStorage.setItem("ambience", JSON.stringify(mix)); } catch (e) {}
                wake(); apply(name);
                listeners.forEach(function(fn) { try { fn(); } catch (e) {} });
            },
            resume: function() { if (Object.keys(mix).length) { wake(); SOUNDS.forEach(apply); } },
            fade: function() { if (master) master.gain.setTargetAtTime(0, ctx.currentTime, 8); },
            listen: function(fn) { listeners.push(fn); },
        };
    }

    const engine = outer || (Audio ? makeEngine() : null);
    if (!outer && engine) window.ambience = engine;
    window.ambienceFade = function() { if (engine) engine.fade(); };

    // ================= the panel on every page =================
    const button = document.getElementById("sounds");
    const panel = document.getElementById("ambience");
    if (!button || !panel) return;
    if (!engine) { button.hidden = true; return; }

    function show() {
        const mix = engine.mix();
        button.classList.toggle("on", engine.playing());
        button.setAttribute("aria-pressed", engine.playing() ? "true" : "false");
        SOUNDS.forEach(function(n) {
            const s = panel.querySelector('input[name="' + n + '"]');
            if (s && document.activeElement !== s) s.value = Math.round((mix[n] || 0) * 100);
        });
    }
    engine.listen(show);
    show();

    button.addEventListener("click", function(e) {
        e.stopPropagation();
        panel.hidden = !panel.hidden;
        if (!panel.hidden) { engine.resume(); show(); }
    });
    document.addEventListener("click", function(e) { if (!panel.hidden && !panel.contains(e.target) && !button.contains(e.target)) panel.hidden = true; });
    document.addEventListener("keydown", function(e) { if (e.key === "Escape") panel.hidden = true; });
    panel.querySelectorAll("input[type=range]").forEach(function(slider) {
        slider.addEventListener("input", function() { engine.set(slider.name, slider.value / 100); });
    });
    panel.querySelectorAll("[data-mix]").forEach(function(b) {
        b.addEventListener("click", function() {
            const chosen = MIXES[b.dataset.mix];
            SOUNDS.forEach(function(n) { engine.set(n, chosen[n] || 0); });
        });
    });
    panel.querySelector("[data-quiet]").addEventListener("click", function() { SOUNDS.forEach(function(n) { engine.set(n, 0); }); });

    if (outer) return;   // in the frame: nothing else to do, the page around us keeps the sound

    // ================= the outermost page =================
    // the mix from last time comes back on your first tap or key on the page
    if (engine.playing()) {
        const wake = function() {
            engine.resume();
            document.removeEventListener("pointerdown", wake, true); document.removeEventListener("keydown", wake, true);
        };
        document.addEventListener("pointerdown", wake, true); document.addEventListener("keydown", wake, true);
    }

    // while sounds play, moving to another page happens inside a full-screen frame, so they don't stop
    let frame = null;
    function sameSite(url) {
        try { const u = new URL(url, location.href); return u.origin === location.origin && !/\.(png|csv|xml|txt|json)$/.test(u.pathname) ? u : null; }
        catch (e) { return null; }
    }
    function openInFrame(url) {
        frame = document.createElement("iframe");
        frame.className = "ambience-frame";
        frame.title = document.title;
        frame.src = url;
        frame.addEventListener("load", function() {
            try {
                const inner = frame.contentWindow;
                document.title = inner.document.title;
                history.replaceState(null, "", inner.location.href);
            } catch (e) {}
            // the page we came from is hidden away, the frame is the page now
            Array.from(document.body.children).forEach(function(el) { if (el !== frame) el.remove(); });
        });
        document.body.appendChild(frame);
        document.documentElement.classList.add("in-frame");
    }
    document.addEventListener("click", function(e) {
        if (frame || !engine.playing() || !engine.running() || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        const a = e.target.closest && e.target.closest("a[href]");
        if (!a || a.target === "_blank" || a.hasAttribute("download") || a.getAttribute("href").charAt(0) === "#") return;
        const url = sameSite(a.href);
        if (!url || (url.pathname === location.pathname && url.search === location.search)) return;
        e.preventDefault();
        openInFrame(url.href);
    });
    document.addEventListener("submit", function(e) {
        const form = e.target;
        if (frame || !engine.playing() || !engine.running() || e.defaultPrevented || (form.method || "get").toLowerCase() !== "get") return;
        const url = sameSite(form.action || location.href);
        if (!url) return;
        e.preventDefault();
        url.search = new URLSearchParams(new FormData(form)).toString();
        openInFrame(url.href);
    });
})();
