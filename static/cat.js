// Ink, the library cat. Real libraries often keep a cat; this one walks along the bottom of the
// screen now and then, sits down, and sometimes says one useful thing about the page you're on.
// House rules so he never gets annoying:
//   - he comes out only after you've been on a page for a while, never right away;
//   - at most one thing per page and six a day, and he never repeats himself until he's said everything;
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
    // ---------- and everything else he likes to say ----------
    // He never says the same thing twice until he has said everything. Facts are real.
    const talk = [
        // about himself
        "I've read every book in this library. Well, I've sat on every book in this library.",
        "The best bookmark is a cat. Just saying.",
        "I knocked a book off a shelf once. It was an accident. Mostly.",
        "I'm not lazy. I'm guarding the poetry section.",
        "My name is Ink. I was named after a spill.",
        "Some cats chase mice. I chase the last line of a chapter.",
        "I like the sound of a page turning. It means you're still here.",
        "I nap in the mystery section. Nobody ever finds me.",
        "Moonlight is the best reading lamp. The second best is an actual lamp.",
        "I don't read fast. I read thoroughly. With my whole body. On the book.",
        "Shh. Somebody in the next room just got to the good part.",
        "If you read one page tonight, that counts. I counted.",
        "I sharpen my claws on the old dictionaries. They don't mind.",
        "Books that smell old are my favorite. Old books smell a little like vanilla.",
        "I have nine lives. I'd spend all of them in a library.",
        "Long books are warmer. More pages to lie on.",
        "You look like someone who'd like a short story tonight.",
        "Every book on this site is free to read. Even for cats.",
        "Did you know you can add books to your shelf? I keep mine under the radiator.",
        "I don't judge books by their covers. I judge them by how warm they are.",
        // real facts about books
        "Mary Shelley started writing Frankenstein when she was 18, on a stormy summer night, for a ghost story contest with friends.",
        "Frankenstein is the scientist's name, not the monster's. The monster never gets a name.",
        "Jane Austen's books came out without her name. The cover of Sense and Sensibility just said: \"By a Lady\".",
        "Pride and Prejudice was first called First Impressions.",
        "Arthur Conan Doyle got tired of Sherlock Holmes and threw him off a waterfall. Readers were so upset that he brought him back.",
        "Sherlock Holmes never says \"Elementary, my dear Watson\" in the original stories.",
        "Dracula is written entirely as letters, diaries and newspaper clippings.",
        "Alice in Wonderland began as a story told on a boat trip on a summer afternoon in 1862.",
        "Lewis Carroll's real name was Charles Dodgson. He taught mathematics.",
        "Emily Dickinson wrote almost 1,800 poems. Only about ten were published while she was alive.",
        "Moby-Dick sold poorly when it came out. Now it's one of the most famous novels ever written.",
        "Edgar Allan Poe wrote one of the first detective stories ever: The Murders in the Rue Morgue, in 1841.",
        "Charles Dickens published his novels in monthly parts, like a TV series. People waited for each episode.",
        "Treasure Island started with a map that Robert Louis Stevenson drew with his stepson.",
        "Mark Twain was born the year Halley's Comet came by, and died the year it came back.",
        "In the book, Dorothy's slippers in The Wonderful Wizard of Oz are silver, not ruby.",
        "The word \"robot\" comes from a Czech play from 1920.",
        "Jules Verne wrote about a trip to the Moon more than a hundred years before people really went.",
        "Libraries have kept cats for centuries, to protect the books from mice. I'm continuing a tradition.",
        "Old paper smells sweet because it slowly breaks down into something close to vanilla.",
    ];
    if (hour >= 22 || hour < 5) talk.push("Still awake? Me too. Cats are night readers.", "Late nights are for one more chapter. Then another one.");
    if (hour >= 5 && hour < 11) talk.push("Good morning. Tea and one chapter?", "Morning reading is the quietest kind.");
    if (hour >= 17 && hour < 22) talk.push("Evening is the best time for a ghost story. Just a short one.");
    const month = new Date().getMonth();
    if (month === 11 || month === 0) talk.push("It's winter. Good weather for a very long book.", "If it snows outside, read something about the sea.");
    try {
        const sounds = (window.top.ambience || window.ambience);
        const mix = sounds ? sounds.mix() : {};
        if (mix.rain) talk.push("Rain on the window. My favorite.");
        if (mix.fire) talk.push("A fire. I'll just lie down here. Don't mind me.");
        if (mix.sea) talk.push("The sea? I don't like water. But I like the sound.");
        if (mix.night) talk.push("Crickets. I'm trying very hard not to chase them.");
    } catch (e) {}

    // he says page tips first, then everything else, and nothing twice until he's said it all
    state.said = state.said || [];
    const pool = tips.map(function(t) { return {id: t.id, text: t.text}; })
        .concat(talk.map(function(text) { return {id: "t:" + text.slice(0, 40), text: text}; }));
    let fresh = pool.filter(function(t) { return state.seen.indexOf(t.id) === -1 && state.said.indexOf(t.id) === -1; });
    if (!fresh.length) { state.said = []; fresh = pool.filter(function(t) { return state.seen.indexOf(t.id) === -1; }); }
    const pageTips = fresh.filter(function(t) { return t.id.indexOf("t:") !== 0; });
    const pick = function(list) { return list[Math.floor(Math.random() * list.length)]; };
    const say = state.tipsToday < 6 ? (pageTips.length && Math.random() < 0.6 ? pick(pageTips) : pick(fresh)) : null;
    const pets = ["prrr…", "mrrp.", "*slow blink*", "prrrrrrr", "(he sniffs your hand)", "*leans into your hand*", "mrow?",
        "(he rolls over. it's a trap.)", "purr purr purr", "*kneads the air*", "(he pretends he didn't like that)", "meow. that means thank you."];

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
        bubble.classList.toggle("left", cat._x > innerWidth * 0.55);
        bubble.hidden = false;
        clearTimeout(cat._quiet);
        cat._quiet = setTimeout(function() { bubble.hidden = true; }, withActions ? 15000 : 2600);
    }

    // he walks to x (pixels from the left) at a cat's pace, facing where he goes
    function walk(cat, x, then) {
        const from = cat._x, distance = Math.abs(x - from);
        cat.classList.remove("sitting");
        cat.classList.toggle("facing-right", x > from);
        const time = calm ? 0 : distance / 110;
        cat.style.transition = calm ? "none" : "transform " + time.toFixed(2) + "s linear";
        cat.style.transform = "translateX(" + Math.round(x) + "px)";
        cat._x = x;
        clearTimeout(cat._arrive);
        cat._arrive = setTimeout(function() { if (then) then(); }, time * 1000 + 50);
    }

    function leave(cat, forGood) {
        cat.querySelector(".cat-bubble").hidden = true;
        cat.classList.remove("napping");
        // out the side he's closer to... or, now and then, across the whole screen
        const right = (cat._x > innerWidth / 2) !== (Math.random() < 0.25);
        if (calm) cat.remove(); else walk(cat, right ? innerWidth + 40 : -100, function() { cat.remove(); });
        if (forGood) put("cat-hidden", true);
    }

    function appear() {
        if (document.hidden) { setTimeout(appear, 5000); return; }
        const cat = make();
        const fromLeft = Math.random() < 0.5;
        cat._x = fromLeft ? -100 : innerWidth + 40;
        cat.style.transform = "translateX(" + cat._x + "px)";
        if (calm) { cat._x = innerWidth * (0.08 + Math.random() * 0.6); cat.style.transform = "translateX(" + cat._x + "px)"; }
        // what he does this time: talk, nap, or just pass by
        const mode = say ? "talk" : (Math.random() < 0.4 ? "nap" : "pass");
        const spot = innerWidth * (0.06 + Math.random() * 0.62);
        requestAnimationFrame(function() { requestAnimationFrame(function() {
            if (mode === "pass") {
                walk(cat, fromLeft ? innerWidth + 40 : -100, function() { cat.remove(); });
                return;
            }
            walk(cat, calm ? cat._x : spot, function() {
                cat.classList.add("sitting");
                cat.classList.toggle("facing-right", cat._x < innerWidth / 2);   // he sits facing the middle of the page
                if (mode === "talk") {
                    speak(cat, say.text, true);
                    if (say.id.indexOf("t:") === 0) state.said.push(say.id); else state.seen.push(say.id);
                    state.tipsToday += 1; put("cat", state);
                    setTimeout(function() { if (cat.isConnected && cat.querySelector(".cat-bubble").hidden) leave(cat, false); }, 30000);
                } else {
                    setTimeout(function() { if (cat.isConnected) { cat.classList.add("napping"); speak(cat, "z z z", false); } }, 1500);
                    setTimeout(function() { if (cat.isConnected) leave(cat, false); }, 26000);
                }
            });
        }); });

        cat.querySelector(".cat-body").addEventListener("click", function() {
            if (cat.classList.contains("napping")) { cat.classList.remove("napping"); speak(cat, "mrr? oh, it's you.", false); return; }
            speak(cat, pick(pets), false);
            cat.classList.remove("purr"); void cat.offsetWidth; cat.classList.add("purr");
        });
        cat.querySelector(".cat-actions").addEventListener("click", function(e) {
            const act = e.target.dataset.act;
            if (act === "ok") cat.querySelector(".cat-bubble").hidden = true;
            if (act === "away") { state.away = true; put("cat", state); leave(cat, false); }
            if (act === "hide") leave(cat, true);
        });
    }

    // not right away: give people time to look at the page first
    const wait = (path.indexOf("/read/") === 0 ? 40 : 15) * 1000 + Math.random() * 10000;
    // when he has nothing to say, he only comes by now and then
    if (say || Math.random() < 0.35) setTimeout(appear, wait);

    window.libraryCat = {show: function() { put("cat-hidden", false); state.away = false; put("cat", state); location.reload(); }};
})();
