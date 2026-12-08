// A reading habit: minutes read each day, a daily goal and a streak of days.
// Everything stays in the reader's browser (and travels with their library card).
(function() {
    const DAYS = "reading:days", GOAL = "reading:goal";

    function load(key, fallback) { try { const v = JSON.parse(localStorage.getItem(key)); return v === null ? fallback : v; } catch (e) { return fallback; } }
    function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} }
    // the reader's own calendar day, like 2026-12-08
    function dayKey(date) {
        const d = date || new Date();
        return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    }

    const habit = {
        dayKey: dayKey,
        days: function() { return load(DAYS, {}); },
        goal: function() { return load(GOAL, 10); },
        setGoal: function(minutes) { save(GOAL, minutes); },
        today: function() { return habit.days()[dayKey()] || 0; },
        add: function(minutes) {
            const days = habit.days(), k = dayKey();
            days[k] = Math.round(((days[k] || 0) + minutes) * 100) / 100;
            // keep a year of days, no more
            const keys = Object.keys(days).sort();
            while (keys.length > 370) delete days[keys.shift()];
            save(DAYS, days);
        },
        // days in a row with at least one minute of reading, ending today (or yesterday, if today hasn't started yet)
        streak: function() {
            const days = habit.days(), d = new Date();
            if (!(days[dayKey(d)] >= 1)) d.setDate(d.getDate() - 1);
            let n = 0;
            while (days[dayKey(d)] >= 1) { n++; d.setDate(d.getDate() - 1); }
            return n;
        },
        // the last n days, oldest first: [{key, minutes}]
        recent: function(n) {
            const days = habit.days(), out = [], d = new Date();
            d.setDate(d.getDate() - (n - 1));
            for (let i = 0; i < n; i++) { out.push({key: dayKey(d), minutes: days[dayKey(d)] || 0}); d.setDate(d.getDate() + 1); }
            return out;
        }
    };
    window.readingHabit = habit;
})();
