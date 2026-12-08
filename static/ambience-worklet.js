// The sounds to read by, made sample by sample on the browser's audio thread (an AudioWorklet).
// Nothing here depends on page timers, so the sound never pauses or stops when the tab is in the
// background, and nothing is a recording, so it never loops: every raindrop, crackle, wave and chirp
// is new. ambience.js sends {name, volume} messages; this file only makes sound.

const TAU = Math.PI * 2;

function onePole(cutoff, rate) { return 1 - Math.exp(-TAU * cutoff / rate); }

// a band-pass filter (RBJ biquad), for raindrops and ticks
function bandpass(freq, q, rate) {
    const w = TAU * freq / rate, alpha = Math.sin(w) / (2 * q), a0 = 1 + alpha;
    return {b0: alpha / a0, b2: -alpha / a0, a1: -2 * Math.cos(w) / a0, a2: (1 - alpha) / a0, x1: 0, x2: 0, y1: 0, y2: 0};
}
function run(f, x) {
    const y = f.b0 * x + f.b2 * f.x2 - f.a1 * f.y1 - f.a2 * f.y2;
    f.x2 = f.x1; f.x1 = x; f.y2 = f.y1; f.y1 = y;
    return y;
}

class Sounds {
    constructor(rate) {
        this.rate = rate;
        this.volume = {rain: 0, fire: 0, sea: 0, night: 0, clock: 0};
        this.level = {rain: 0, fire: 0, sea: 0, night: 0, clock: 0};
        this.master = 1; this.masterTarget = 1;
        this.smooth = 1 - Math.exp(-1 / (0.4 * rate));      // volume changes glide over ~0.4 s
        this.brown = 0;
        // rain
        this.r = {lp1: 0, lp2: 0, hp: 0, bp: 0, drops: [], next: 0, a: onePole(1400, rate), b: onePole(5000, rate), c: onePole(1500, rate)};
        // fire
        this.f = {lp: 0, roar: 0.5, roarTo: 0.5, wander: 0, crackles: [], next: 0, a: onePole(420, rate)};
        // sea
        this.s = {lp: 0, lp2: 0, swell: 0.05, to: 0.06, tau: 1, cut: 380, cutTo: 380, phase: "fall", left: 0};
        // night
        this.n = {lp: 0, a: onePole(260, rate), crickets: [
            {pitch: 4300, pan: -0.6, next: 0, pulses: 0, at: 0, phase: 0},
            {pitch: 4750, pan: 0.5, next: rate * 0.4, pulses: 0, at: 0, phase: 0}]};
        // clock
        this.c = {next: 0, tock: false, ticks: []};
    }

    seconds(s) { return Math.round(s * this.rate); }

    sample(out) {   // out = [left, right]
        const rate = this.rate;
        const white = Math.random() * 2 - 1;
        this.brown = (this.brown + 0.02 * white) / 1.02;
        const brown = this.brown * 3.5;
        let mono = 0, left = 0, right = 0;

        for (const name in this.volume) {
            const target = this.volume[name] * this.volume[name];
            this.level[name] += (target - this.level[name]) * this.smooth;
        }
        this.master += (this.masterTarget - this.master) * (this.masterTarget < this.master ? 1 / (8 * rate) : this.smooth);

        // ---------- rain: a soft hiss, a brighter patter and single drops ----------
        if (this.level.rain > 0.0001) {
            const r = this.r;
            r.lp1 += r.a * (white - r.lp1); r.lp2 += r.a * (r.lp1 - r.lp2);
            r.hp += r.c * (white - r.hp); r.bp += r.b * ((white - r.hp) - r.bp);
            let v = r.lp2 * 0.9 + r.bp * 0.25;
            if (--r.next <= 0) {
                r.next = this.seconds(0.015 + Math.random() * 0.09);
                if (r.drops.length < 8) r.drops.push({f: bandpass(1800 + Math.random() * 4000, 1.2, rate), amp: 0.08 + Math.random() * 0.22,
                    decay: Math.exp(-1 / this.seconds(0.004 + Math.random() * 0.007))});
            }
            for (let i = r.drops.length - 1; i >= 0; i--) {
                const d = r.drops[i];
                v += run(d.f, white) * d.amp; d.amp *= d.decay;
                if (d.amp < 0.0005) r.drops.splice(i, 1);
            }
            mono += v * this.level.rain;
        }

        // ---------- fire: a low roar that breathes, and crackles ----------
        if (this.level.fire > 0.0001) {
            const f = this.f;
            f.lp += f.a * (brown - f.lp);
            if (--f.wander <= 0) { f.wander = this.seconds(0.3); f.roarTo = 0.35 + Math.random() * 0.3; }
            f.roar += (f.roarTo - f.roar) * (1 / (0.3 * rate));
            let v = f.lp * f.roar * 1.4;
            if (--f.next <= 0) {
                f.next = this.seconds(0.06 + Math.random() * 0.5);
                const pops = Math.random() < 0.15 ? 3 + Math.floor(Math.random() * 5) : 1;
                for (let i = 0; i < pops && f.crackles.length < 10; i++)
                    f.crackles.push({wait: this.seconds(i * (0.01 + Math.random() * 0.04)), amp: 0.25 + Math.random() * 0.6, hp: 0,
                        decay: Math.exp(-1 / this.seconds(0.0015 + Math.random() * 0.004))});
            }
            for (let i = f.crackles.length - 1; i >= 0; i--) {
                const c = f.crackles[i];
                if (c.wait > 0) { c.wait--; continue; }
                c.hp += 0.5 * (white - c.hp);
                v += (white - c.hp) * c.amp; c.amp *= c.decay;
                if (c.amp < 0.001) f.crackles.splice(i, 1);
            }
            mono += v * this.level.fire;
        }

        // ---------- the sea: waves that rise for a few seconds and fall back ----------
        if (this.level.sea > 0.0001) {
            const s = this.s;
            if (--s.left <= 0) {
                if (s.phase === "fall") {
                    s.phase = "rise"; const t = 2.5 + Math.random() * 2;
                    s.left = this.seconds(t); s.to = 0.5 + Math.random() * 0.35; s.tau = t / 3; s.cutTo = 1300;
                } else {
                    s.phase = "fall"; const t = 4 + Math.random() * 3;
                    s.left = this.seconds(t); s.to = 0.06; s.tau = t / 3; s.cutTo = 380;
                }
            }
            const k = 1 / (s.tau * rate);
            s.swell += (s.to - s.swell) * k; s.cut += (s.cutTo - s.cut) * k;
            const a = onePole(s.cut, rate);
            s.lp += a * (brown - s.lp); s.lp2 += a * (s.lp - s.lp2);
            mono += (s.lp2 * 1.3 + white * 0.03) * s.swell * this.level.sea;
        }

        // ---------- a summer night: a soft wind and two crickets, left and right ----------
        if (this.level.night > 0.0001) {
            const n = this.n;
            n.lp += n.a * (brown - n.lp);
            mono += n.lp * 0.5 * this.level.night;
            for (const c of n.crickets) {
                if (--c.next <= 0) { c.next = this.seconds(0.55 + Math.random() * 0.6); c.pulses = 3 + Math.floor(Math.random() * 2); c.at = 0; }
                if (c.pulses > 0) {
                    const p = c.at / rate, inPulse = p % 0.045;
                    let env = 0;
                    if (inPulse < 0.008) env = inPulse / 0.008; else if (inPulse < 0.03) env = 1 - (inPulse - 0.008) / 0.022;
                    c.phase += TAU * c.pitch / rate;
                    const v = Math.sin(c.phase) * env * 0.09 * this.level.night;
                    left += v * (1 - c.pan) / 2; right += v * (1 + c.pan) / 2;
                    c.at++;
                    if (c.at >= this.seconds(0.045 * c.pulses)) c.pulses = 0;
                }
            }
        }

        // ---------- an old clock: tick, tock ----------
        if (this.level.clock > 0.0001) {
            const c = this.c;
            if (--c.next <= 0) {
                c.next = this.rate;
                c.ticks.push({f: bandpass(c.tock ? 1700 : 2300, 1.2, rate), amp: 1.2, decay: Math.exp(-1 / this.seconds(0.006)),
                    tone: c.tock ? 900 : 1200, phase: 0, toneAmp: 0.08, toneDecay: Math.exp(-1 / this.seconds(0.012))});
                c.tock = !c.tock;
            }
            let v = 0;
            for (let i = c.ticks.length - 1; i >= 0; i--) {
                const t = c.ticks[i];
                t.phase += TAU * t.tone / rate;
                v += run(t.f, white) * t.amp + Math.sin(t.phase) * t.toneAmp;
                t.amp *= t.decay; t.toneAmp *= t.toneDecay;
                if (t.amp < 0.0005 && t.toneAmp < 0.0005) c.ticks.splice(i, 1);
            }
            mono += v * this.level.clock;
        }

        const m = this.master * 0.9;
        out[0] = Math.tanh((mono + left) * m);   // tanh: never clips, even with everything at full
        out[1] = Math.tanh((mono + right) * m);
    }
}

if (typeof AudioWorkletProcessor !== "undefined") {
    class AmbienceProcessor extends AudioWorkletProcessor {
        constructor() {
            super();
            this.sounds = new Sounds(sampleRate);
            this.pair = [0, 0];
            this.port.onmessage = (e) => {
                const d = e.data || {};
                if (d.name in this.sounds.volume) this.sounds.volume[d.name] = Math.max(0, Math.min(1, d.volume));
                if (d.fade) this.sounds.masterTarget = 0;
                if (d.wake) this.sounds.masterTarget = 1;
            };
        }
        process(inputs, outputs) {
            const out = outputs[0], l = out[0], r = out[1] || out[0];
            for (let i = 0; i < l.length; i++) { this.sounds.sample(this.pair); l[i] = this.pair[0]; r[i] = this.pair[1]; }
            return true;
        }
    }
    registerProcessor("ambience", AmbienceProcessor);
}
if (typeof module !== "undefined") module.exports = {Sounds};
