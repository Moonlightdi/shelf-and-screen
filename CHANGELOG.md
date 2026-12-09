# Changelog

How Shelf & Screen grew, version by version. Dates are the real dates of the commits in this repository.

## 3.1.1 · The ledger: from the first reader, and month by month · December 9, 2026

- The About page used to hide its numbers until 25 readers had come. Now the ledger shows from the very first reader.
- Two new numbers in the ledger: readers this month and readers today.

## 3.1 · 500 emoji books · December 9, 2026

- 310 more books in the emoji game, 500 in all: Greek plays and Japanese novels, picture books (The Gruffalo, Goodnight Moon), Roald Dahl, Dr. Seuss, Dog Man, all seven Harry Potter books, manga (One Piece, Naruto), today's favorites (A Court of Thorns and Roses, The Midnight Library) and true stories (Sapiens, A Brief History of Time).
- A book you've answered never comes back, the five of the day included. When you've guessed them all, the game says so instead of starting over.

## 3.0.1 · Short reads fixed · December 9, 2026

- The short reads shelf could break when Project Gutenberg's catalog had a row with missing fields. Now every value is checked, broken rows are skipped, and a half-downloaded catalog is thrown away and downloaded again.

## 3.0 · Emoji books · December 9, 2026

- **The new daily game** (`/daily`): five classics a day, each told in emojis (🐋⚓🌊🦵😤). Pick the title from six. A miss gives a clue, first the year, then the author; you get 3, 2 or 1 points. The answer shows the cover and opens the book, free to read here. Share your day as a row of colored squares, and keep a streak.
- 190 books, from Aesop and Homer to Harry Potter and The Hunger Games; each one comes back only after all the others. The answers stay on the server.
- **Endless mode:** after the five books of the day, "keep playing" brings random books, none twice until you've had them all.
- Only emojis that every computer can draw (a few newer ones were swapped for older ones).
- The color game moved to the research page, where it belongs to the study. Its first clue now shows the cover's five colors as crisp bands with a soft shine, and names them in words.

## 2.9 · A new daily game, faster languages · December 9, 2026

- **The daily game, redone:** a real cover is hidden in a window. First you see only its colors, floating like a cloud (exactly what the machine sees, so the study stays fair: only first guesses count). Every miss opens the cover more: big pixels, then smaller ones, and at the end the cover turns around and shows itself.

- A page in another language now opens as soon as the words **on the screen** are translated (about a quarter of the page); the rest is translated quietly while you read. The page never waits longer than 2.5 seconds.

## 2.8 · A study you can read, new books to read, a cat with a lot to say · December 9, 2026

- **The study is now a story** (`/research`): the short answer first, in big letters; then a wall of 64 real covers from the study, all mixed up, where you tap a cover to see its genre (can you find the horror?); then every genre as a card with real covers and one plain sentence. All the numbers, charts and the confusion table are still there under "see all the numbers". "What I learned" and the method are unchanged.
- **Sounds never stop:** the sounds are now made on the browser's audio thread (an AudioWorklet), so they keep going when the tab is in the background, with no pauses, and still never loop.
- **Ink the cat** says something different every time: page tips, real facts about books and authors, things a library cat would say, lines for late nights, winter and the sounds you're playing. He comes in from either side, sits in a different spot, sometimes naps, sometimes just walks past.
- **Books that aren't free** now say why (copyright) and where to get them: see if Open Library can lend it, find it in a library nearby, or read a free short story now.
- **Languages:** while a page is translated, a soft moon shows instead of the English text, and the server translates the parts of a page at the same time, so pages switch faster.
- Book descriptions no longer show Markdown stars.
- **New books can be read legally:** books still under copyright now show the ways that really exist for that book: the first pages free (the publisher's sample on Google Books, opened right inside the library) and, when Open Library's lending library has it, a free loan, like borrowing from a real library.
- **The contents** of a book look clean and modern, and the captions under old illustrations ("CAROLINE BINGLEY.") no longer show up as chapters.
- The color squares on book pages are gone; the colors are still said in words.

## 2.7 · Sounds to read by · December 9, 2026

- **Sounds to read by** (the headphones in the header): rain on the window, a fireplace, the sea, a summer night with crickets and an old clock. Mix them with sliders, or pick a mix: rainy night, by the fire, seaside, summer night.
- Nothing is downloaded: every sound is made live in the browser with the Web Audio API, from noise shaped by filters and little clicks and chirps on random timers, so it never loops or repeats.
- **The sound never stops** while you move around the site: turning a page, opening another book or searching doesn't cut it. The address bar, the title and the back button work as usual.
- The mix is remembered and comes back with your first tap. When the reader's sleep timer dims the page, the sounds fade out with it.

## 2.6 · The library in other languages · December 8, 2026

- **A language menu** (the globe in the header): English, Español, Қазақша, Français, Deutsch, Português, Italiano, Türkçe, 中文, 日本語, 한국어 and हिन्दी.
- **Everything is translated,** menus and buttons, book descriptions and the free books themselves, page by page as you read. Translations are made by machine and kept in the database, so each paragraph is translated once and then opens instantly for every reader.
- "Listen" reads the page aloud in the chosen language. Card numbers, club codes and the name of the library stay as they are.

## 2.5 · A cleaner look · December 8, 2026

- **One typeface:** the whole site now uses Figtree, a clean modern sans-serif, instead of three fonts (a serif for headings, a typewriter for labels, a rounded font for text). Headings are bold and tight, small labels are uppercase.
- **No more old paper:** the beige catalog cards, slips and letters are now plain white cards with soft corners, and buttons are white and dark pills. Less decoration, easier to read.
- The sepia mode in the reader stays, for people who like reading on warm paper.

## 2.4 · Book clubs for classes and libraries · December 8, 2026

- **Ink, the library cat:** a small black cat walks along the bottom of the screen now and then, sits down and sometimes says one useful thing about the page you're on. He waits until you've looked around, says at most one tip per page and four a day, never repeats himself, purrs when you tap him, and leaves for the day ("not now") or for good ("hide the cat", or the switch on the access page). With calm motion on he doesn't walk.
- **Display & access** (`/access`): bigger text, high contrast, calm motion (no animations or snow) and an easy-to-read font for low vision and dyslexia. Settings apply before the page is drawn, so nothing flashes.
- **Colors in words:** for people who don't tell some colors apart, every book page names its cover colors ("blood red · ink black · old paper"), screen readers hear them, and any color picked in the color search gets a name.
- **What does it mean?** Select an old word in the reader ("countenance", "hither") and a small library card explains it, from the Free Dictionary API.
- **Book clubs:** a teacher or librarian starts a club for a book and gets a six-letter code. Members read on their own phones; the club page shows how many joined, read this week and finished, how far everyone got, and the notes they left in the margins. No names are collected.

## 2.3 · Gifts, feelings and a little free library · December 8, 2026

- **Give a book with a dedication:** write a few words on the first page and send the link; the person opens a flyleaf with your handwriting before the book.
- **How did it make you feel?** One word per reader on every book page, and the share of readers who felt the same.
- **Read together:** send a friend a link to the book you are reading and see each other's page as you go ("Anya · page 15, 3 ahead, no spoilers!"). Up to six readers, no accounts.
- **The little free library:** take a slip with a stranger's book recommendation, leave one for the next person.
- **Reading tools:** listen (the page is read aloud, paragraph by paragraph), a 20-minute sleep timer that dims the page and keeps your place, and easy reading with clearer letters and a reading ruler.
- The home page shows how many pages the whole library read this month.

## 2.2 · Strangers who read the same book · December 8, 2026

- **Letters on the last page:** when you finish a book, you find a letter from the last person who finished it, and you can leave one for the next. One letter per reader per book, no links, unkind letters can be reported.
- **Tonight in the library:** the home page shows how many readers are here tonight and the newest notes people left in the margins. A note links straight to its paragraph, which glows for a moment.
- **Share a line:** select words in the reader and get them typed on a library card picture.
- **Reading habit:** the reader counts real minutes of reading, with a daily goal, a streak and eight weeks of reading days on the shelf page.

## 2.1 · New Year at the night library · December 8, 2026

- From December 1 to January 10 the site gets warm string lights, quiet snow (it can be turned off, and it is off for people who prefer reduced motion), a winter reading shelf of eight free classics and a countdown to the New Year.

## 2.0 · From a website to a platform · December 7, 2026

- **People against the machine:** the daily cover game became the second part of the research. Readers' first guesses are saved anonymously and compared with the color-only machine, with 95% confidence intervals and a confusion table. The raw answers can be downloaded.
- **Find a book by its color**, or by a color from a photo, compared in CIE Lab space. Later the same day: mixing two colors and "show more".
- **Library cards:** keep your shelf on every device without a name, email or password.
- **One design language:** a night library with book-title headings, typewriter labels and paper tags instead of glowing buttons, and app-like tabs at the bottom on phones.
- **Book pages** show books that look like this one; a new **About** page tells the story with live, anonymous numbers.
- **The reader** opens the fullest edition of every book, with a contents card and whole-book progress.
- **Tonight's picks** change every night, from 209 public-domain classics.
- **Shelf Wrapped** gets a color of the year and a picture in the style of a library catalog card.
- **Quality:** automatic tests on every commit (35 at the end of the day), Google Lighthouse 100 for accessibility and SEO, a friendly page when Project Gutenberg is down, and fixes found along the way (a startup crash, a cached login page, a blank page in previews).

## 1.2 · Reading feels less like homework · November 29–30, 2026

- Cleaned the research data (25 duplicate covers removed) and recounted: colors alone guess the genre 18% of the time, against 12% by chance.
- Continue reading card on the home page, search by author, a custom 404 page.
- **Shelf Wrapped:** a yearly reading summary told in stories.

## 1.1 · Can you judge a book by its cover? · November 20–24, 2026

- **The research:** 1,200 covers from eight genres, a nearest-centroid "judge" tested with 5-fold cross-validation, and a results page.
- **Today's drawer:** a daily game of five covers, the same for everyone.
- The site can be installed on a phone as an app and works offline.
- The reader opens whole books with a chapter menu, and matches books by author as well as title.

## 1.0 · CS50 final project, first published here · November 17, 2026

- Search for a book; its cover colors (k-means written from scratch) decide its mood, play it as a melody and suggest films with the same feeling.
- A reader for public-domain books with night, light and sepia themes, margin notes and a sky that changes with the story.
- Blind date with a book, a shelf that becomes a constellation, short reads, First Lines and audiobooks.

## Next

- Put the site online for everyone.
- Collect enough guesses (500+) to write up part two of the research.
- More languages for the reader.
