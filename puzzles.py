# Emoji books: the daily game. Five classics a day, each told in a few emojis.
# A miss gives a clue (the year, then the author); the answer opens the book, which is free to read here.
# The answers stay on the server, so the game can't be won by looking at the page's code.
import random
from datetime import date

from flask import Blueprint, jsonify, render_template, request

from app import count, search_book

puzzles = Blueprint("puzzles", __name__)

# (title, author, year first published, emojis). Most are free to read on the site; the newer ones can be borrowed.
BOOKS = [
    ("Moby-Dick", "Herman Melville", 1851, "🐋⚓🌊🦵😤"),
    ("Frankenstein", "Mary Shelley", 1818, "🧪⚡🧟👨‍🔬❄️"),
    ("Dracula", "Bram Stoker", 1897, "🧛🏰🦇🌕🧄"),
    ("Pride and Prejudice", "Jane Austen", 1813, "👒💃🕺🤨💍"),
    ("Alice's Adventures in Wonderland", "Lewis Carroll", 1865, "🐇⏰🎩🍄☕"),
    ("The Adventures of Sherlock Holmes", "Arthur Conan Doyle", 1892, "🕵️🔍🎻🌫️🧩"),
    ("Romeo and Juliet", "William Shakespeare", 1597, "💑🌹🏰🗡️🧪"),
    ("The Wonderful Wizard of Oz", "L. Frank Baum", 1900, "🌪️👠🦁🤖🌾"),
    ("Peter Pan", "J. M. Barrie", 1911, "🧚👦🏴‍☠️🐊⏰"),
    ("Treasure Island", "Robert Louis Stevenson", 1883, "🏴‍☠️🗺️🦜💰🏝️"),
    ("Strange Case of Dr Jekyll and Mr Hyde", "Robert Louis Stevenson", 1886, "👨‍⚕️🧪😇➡️😈"),
    ("Twenty Thousand Leagues Under the Seas", "Jules Verne", 1870, "🌊⬇️🐙🧭🐚"),
    ("Around the World in Eighty Days", "Jules Verne", 1872, "🌍8️⃣0️⃣📅🚂"),
    ("The Time Machine", "H. G. Wells", 1895, "⏳⚙️🕰️➡️🌍"),
    ("The War of the Worlds", "H. G. Wells", 1898, "👽🛸🔥🏙️🦠"),
    ("The Invisible Man", "H. G. Wells", 1897, "👻🕶️🤕🧥🎩"),
    ("Little Women", "Louisa May Alcott", 1868, "👧👧👧👧✍️🎄"),
    ("The Picture of Dorian Gray", "Oscar Wilde", 1890, "🖼️😇👴😈🌹"),
    ("Jane Eyre", "Charlotte Brontë", 1847, "👩‍🏫🏚️🔥🕯️💍"),
    ("Wuthering Heights", "Emily Brontë", 1847, "🌬️⛰️💔👻🏚️"),
    ("A Christmas Carol", "Charles Dickens", 1843, "🎄👴💰👻👻👻"),
    ("Great Expectations", "Charles Dickens", 1861, "👦💰👰🕰️🎂"),
    ("Oliver Twist", "Charles Dickens", 1838, "👦🥣🙏➕🎩"),
    ("The Adventures of Tom Sawyer", "Mark Twain", 1876, "👦🖌️🏚️🕳️🏝️"),
    ("Adventures of Huckleberry Finn", "Mark Twain", 1884, "👦🛶🌊🌙🎣"),
    ("The Hound of the Baskervilles", "Arthur Conan Doyle", 1902, "🐕🔥🌫️🕵️🏚️"),
    ("The Jungle Book", "Rudyard Kipling", 1894, "👦🐻🐍🐅🌴"),
    ("Robinson Crusoe", "Daniel Defoe", 1719, "🏝️🧔👣🦜⛵"),
    ("Gulliver's Travels", "Jonathan Swift", 1726, "🧍‍♂️🧵🐜🐜🏝️"),
    ("The Count of Monte Cristo", "Alexandre Dumas", 1844, "⛓️🏰💎🗡️😤"),
    ("The Three Musketeers", "Alexandre Dumas", 1844, "🤺🤺🤺➕1️⃣👑"),
    ("Les Misérables", "Victor Hugo", 1862, "🥖👮🕯️👧🎶"),
    ("The Hunchback of Notre-Dame", "Victor Hugo", 1831, "🔔⛪💃🐐❤️"),
    ("Don Quixote", "Miguel de Cervantes", 1605, "🐴🛡️🌬️⚔️🤪"),
    ("The Odyssey", "Homer", -700, "🚢🌊👁️🐑🏠"),
    ("Grimms' Fairy Tales", "Brothers Grimm", 1812, "🍎👸🐺🏠🍬"),
    ("Heidi", "Johanna Spyri", 1881, "👧🏔️🐐🧀👴"),
    ("Black Beauty", "Anna Sewell", 1877, "🐴🖤🏇❤️"),
    ("The Secret Garden", "Frances Hodgson Burnett", 1911, "🔑🚪🌹👧🐦"),
    ("Anne of Green Gables", "L. M. Montgomery", 1908, "👩‍🦰🏡🌳📚🍰"),
    ("The Call of the Wild", "Jack London", 1903, "🐕❄️🛷🐺⛏️"),
    ("White Fang", "Jack London", 1906, "🐺❄️🐕🏠❤️"),
    ("The Phantom of the Opera", "Gaston Leroux", 1910, "🎭🎶🕯️👻🎹"),
    ("The Legend of Sleepy Hollow", "Washington Irving", 1820, "🐴🎃🌙😱🍂"),
    ("The Adventures of Pinocchio", "Carlo Collodi", 1883, "🌲👦🤥👃🐋"),
    ("The Metamorphosis", "Franz Kafka", 1915, "🛏️🐛😱🍎🚪"),
    ("Hamlet", "William Shakespeare", 1603, "💀🤔👑🗡️👻"),
    ("Macbeth", "William Shakespeare", 1623, "🧙‍♀️🧙‍♀️🧙‍♀️👑🗡️"),
    ("The Scarlet Letter", "Nathaniel Hawthorne", 1850, "🅰️❤️⛪👶🌲"),
    ("The Great Gatsby", "F. Scott Fitzgerald", 1925, "💰🥂🏠💚🚗"),
    ("Emma", "Jane Austen", 1815, "👩💘🤝🙅‍♀️🎀"),
    ("The Wind in the Willows", "Kenneth Grahame", 1908, "🐸🐀🦡🚗🌾"),
    ("The Importance of Being Earnest", "Oscar Wilde", 1895, "👨👨🎭🍰👜"),
    ("Winnie-the-Pooh", "A. A. Milne", 1926, "🐻🍯🐷🐯🎈"),
    ("Journey to the Center of the Earth", "Jules Verne", 1864, "🌋⬇️🦖🍄🌍"),
    ("The Lost World", "Arthur Conan Doyle", 1912, "🦕🌴🧔🗺️📸"),
    ("Siddhartha", "Hermann Hesse", 1922, "🧘🌊🛶🌸🕊️"),
    ("The Tale of Peter Rabbit", "Beatrix Potter", 1902, "🐇🥕🧥👨‍🌾🥬"),
    ("One Thousand and One Nights", "Anonymous", 800, "🧞🏮🐫🌙📖"),
    ("The Merry Adventures of Robin Hood", "Howard Pyle", 1883, "🏹🌳💰➡️🧑‍🤝‍🧑"),
    ("Le Morte d'Arthur", "Thomas Malory", 1485, "⚔️⛰️👑🛡️🧙"),
    ("The Swiss Family Robinson", "Johann David Wyss", 1812, "👨‍👩‍👦‍👦🏝️🌳🏠🐘"),
    ("Sense and Sensibility", "Jane Austen", 1811, "👭🧠❤️☔💌"),
    ("The Raven and Other Poems", "Edgar Allan Poe", 1845, "🐦🚪🌙🕯️💀"),
    ("The Prince", "Niccolò Machiavelli", 1532, "🦊🦁👑♟️📜"),
    ("Kidnapped", "Robert Louis Stevenson", 1886, "👦⛵⛰️🗡️🏃"),
    ("A Little Princess", "Frances Hodgson Burnett", 1905, "👧👑🏫🕯️🐒"),
    ("The Velveteen Rabbit", "Margery Williams", 1922, "🐰🧸❤️✨👦"),
    ("Five Children and It", "E. Nesbit", 1902, "👧👦👧👦👶🏖️✨"),
    ("The Railway Children", "E. Nesbit", 1906, "👧👦👧🚂🚩"),
    ("Sleeping Beauty and Other Fairy Tales", "Charles Perrault", 1697, "👸😴🌹🧙‍♀️🏰"),
    ("The Sorrows of Young Werther", "Johann Wolfgang von Goethe", 1774, "💌💔🌸🧥😢"),
    # fairy tales and old stories
    ("Beauty and the Beast", "Jeanne-Marie Leprince de Beaumont", 1756, "🌹👸🐗🏰🕯️"),
    ("The Snow Queen", "Hans Christian Andersen", 1844, "❄️👑🧊👦🌹"),
    ("The Little Mermaid", "Hans Christian Andersen", 1837, "🧜‍♀️🌊🤐🦵🏰"),
    ("The Ugly Duckling", "Hans Christian Andersen", 1843, "🐣😢❄️🦢✨"),
    ("The Emperor's New Clothes", "Hans Christian Andersen", 1837, "👑🧥❌😳👶"),
    ("Thumbelina", "Hans Christian Andersen", 1835, "🌷👧🐸🐭🐦"),
    ("The Little Match Girl", "Hans Christian Andersen", 1845, "👧🔥❄️🕯️⭐"),
    ("Aesop's Fables", "Aesop", -550, "🐢🐇🏁🦊🍇"),
    ("English Fairy Tales", "Joseph Jacobs", 1890, "🐷🐷🐷🐺🏠"),
    ("The Nutcracker and the Mouse King", "E. T. A. Hoffmann", 1816, "🎄🥜👑🐭💃"),
    ("A Visit from St. Nicholas", "Clement Clarke Moore", 1823, "🎅🦌🦌🌙🏠🎁"),
    ("The Pied Piper of Hamelin", "Robert Browning", 1842, "🎶🐀🐀🐀👧👦"),
    ("The Owl and the Pussy-cat", "Edward Lear", 1871, "🦉🐱⛵🍯🌙💍"),
    ("Rip Van Winkle", "Washington Irving", 1819, "👴😴⏳🧔🍺"),
    ("The Monkey's Paw", "W. W. Jacobs", 1902, "🐒🐾🙏🙏🙏😱"),
    ("The Gift of the Magi", "O. Henry", 1905, "💇‍♀️⌚🎁💑🎄"),
    ("The Necklace", "Guy de Maupassant", 1884, "💎💃😱💸⏳"),
    ("Just So Stories", "Rudyard Kipling", 1902, "🐘👃🐆🐫❓"),
    ("The Princess and the Goblin", "George MacDonald", 1872, "👸👺⛰️🧶🗝️"),
    ("Through the Looking-Glass", "Lewis Carroll", 1871, "♟️👑🐑🥚👧"),
    ("The Wonderful Adventures of Nils", "Selma Lagerlöf", 1906, "👦🦢🌍🐭🏡"),
    ("Pollyanna", "Eleanor H. Porter", 1913, "👧😊🌈🎁🙃"),
    ("The Story of Doctor Dolittle", "Hugh Lofting", 1920, "👨‍⚕️🐒🦜🐶🗣️"),
    # epics and very old books
    ("The Iliad", "Homer", -750, "🐴🏰⚔️🛡️🦶"),
    ("The Epic of Gilgamesh", "Anonymous", -1200, "👑🤝🦁🌊🌿"),
    ("The Republic", "Plato", -375, "🏛️🕳️🔥👥☀️"),
    ("The Art of War", "Sun Tzu", -500, "⚔️🧠🏯♟️📜"),
    ("Meditations", "Marcus Aurelius", 180, "🏛️🧘✍️👑🌅"),
    ("The Tale of Genji", "Murasaki Shikibu", 1010, "🌸👘🏯💌🌙"),
    ("The Divine Comedy", "Dante Alighieri", 1320, "🔥⛰️😇🚶‍♂️📜"),
    ("The Canterbury Tales", "Geoffrey Chaucer", 1400, "🐴⛪🗣️📜🚶"),
    ("Journey to the West", "Wu Cheng'en", 1592, "🐒☁️🐷🧘🗺️"),
    ("Paradise Lost", "John Milton", 1667, "🍎🐍😈👫🌍"),
    # Shakespeare
    ("A Midsummer Night's Dream", "William Shakespeare", 1600, "🌙🌲🧚🐴💤"),
    ("The Tempest", "William Shakespeare", 1623, "🌊⛈️🏝️🧙‍♂️📖"),
    ("Othello", "William Shakespeare", 1622, "💍🧣😠💔🗡️"),
    ("King Lear", "William Shakespeare", 1608, "👑👧👧👧⛈️"),
    ("Julius Caesar", "William Shakespeare", 1623, "🏛️👑🗡️🗡️🗡️"),
    ("Twelfth Night", "William Shakespeare", 1623, "👯🌊👗🎭💌"),
    ("Shakespeare's Sonnets", "William Shakespeare", 1609, "📜❤️🌹⏳1️⃣4️⃣"),
    # novels and stories of the 1700s-1900s
    ("Faust", "Johann Wolfgang von Goethe", 1808, "📚😈🤝✍️🔥"),
    ("Candide", "Voltaire", 1759, "😄🌍💥🌱🏡"),
    ("Madame Bovary", "Gustave Flaubert", 1857, "👩📚💭💸☠️"),
    ("War and Peace", "Leo Tolstoy", 1869, "⚔️🕊️💃🐎❄️"),
    ("Anna Karenina", "Leo Tolstoy", 1878, "💃💔🚂❄️👗"),
    ("A Tale of Two Cities", "Charles Dickens", 1859, "🏙️🏙️⚔️🧶👑"),
    ("Ivanhoe", "Walter Scott", 1819, "🛡️⚔️🏰🏹👑"),
    ("The Last of the Mohicans", "James Fenimore Cooper", 1826, "🌲🏹🛶⚔️🦌"),
    ("The Man in the Iron Mask", "Alexandre Dumas", 1850, "👑😷⛓️👬🏰"),
    ("Cyrano de Bergerac", "Edmond Rostand", 1897, "👃✍️💌🌙🗡️"),
    ("The Turn of the Screw", "Henry James", 1898, "👻👧👦🏰🔩"),
    ("The Tell-Tale Heart", "Edgar Allan Poe", 1843, "❤️🔊👁️😱🛏️"),
    ("The Murders in the Rue Morgue", "Edgar Allan Poe", 1841, "🐒🔪🏙️🕵️🔒"),
    ("The Yellow Wallpaper", "Charlotte Perkins Gilman", 1892, "🟨🧱👩🌀🔒"),
    ("The Awakening", "Kate Chopin", 1899, "👩🌊🎹🦜💭"),
    ("Ethan Frome", "Edith Wharton", 1911, "❄️🛷💔🏚️👫"),
    ("My Ántonia", "Willa Cather", 1918, "🌾👧🏡🚂🌻"),
    ("Walden", "Henry David Thoreau", 1854, "🌲🏡🛶🧔📖"),
    ("Leaves of Grass", "Walt Whitman", 1855, "🌿📖🎶🧔🌎"),
    ("The Story of My Life", "Helen Keller", 1903, "👧💧✋📖🌟"),
    ("Heart of Darkness", "Joseph Conrad", 1899, "🚤🌴🖤😱🗺️"),
    ("The Trial", "Franz Kafka", 1925, "⚖️😟🚪📜❓"),
    ("A Study in Scarlet", "Arthur Conan Doyle", 1887, "🕵️🔴✍️🧪🏙️"),
    ("The Mysterious Affair at Styles", "Agatha Christie", 1920, "🕵️🥚☕☠️🏡"),
    ("The Secret Adversary", "Agatha Christie", 1922, "🕵️‍♀️🕵️📜🔍💼"),
    ("The Thirty-Nine Steps", "John Buchan", 1915, "🏃‍♂️🚂⛰️🕵️3️⃣9️⃣"),
    ("The Scarlet Pimpernel", "Baroness Orczy", 1905, "🌺🎭🗡️🚢👑"),
    ("King Solomon's Mines", "H. Rider Haggard", 1885, "💎👑⛰️🗺️🐘"),
    ("The Mysterious Island", "Jules Verne", 1875, "🎈🏝️🔥⚙️🐒"),
    ("Five Weeks in a Balloon", "Jules Verne", 1863, "🎈🌍🦁🏜️5️⃣"),
    ("The Island of Doctor Moreau", "H. G. Wells", 1896, "🏝️👨‍🔬🐷🐶🧪"),
    ("The First Men in the Moon", "H. G. Wells", 1901, "🌕🚀👨👨🐜"),
    ("Flatland", "Edwin A. Abbott", 1884, "🔺⬛⚪📏➡️🧊"),
    ("R.U.R.", "Karel Čapek", 1920, "🤖🏭✊👨‍🔬🎭"),
    ("Metropolis", "Thea von Harbou", 1925, "🏙️🤖⚙️👩💔"),
    ("The Call of Cthulhu", "H. P. Lovecraft", 1928, "🐙🌊😱🗿👁️"),
    # newer books everyone knows (not free to read here, but you can borrow them)
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", 1997, "⚡👓🧙‍♂️🦉🏰"),
    ("Harry Potter and the Chamber of Secrets", "J. K. Rowling", 1998, "🐍🚪📓🧙‍♂️🚗"),
    ("The Hobbit", "J. R. R. Tolkien", 1937, "💍🐉⛰️🧙‍♂️🏡"),
    ("The Lord of the Rings", "J. R. R. Tolkien", 1954, "💍🌋🧙‍♂️🗡️👁️"),
    ("The Lion, the Witch and the Wardrobe", "C. S. Lewis", 1950, "🦁🧙‍♀️🚪❄️🧒"),
    ("The Hunger Games", "Suzanne Collins", 2008, "🏹🔥👧🍞🐦"),
    ("Percy Jackson and the Lightning Thief", "Rick Riordan", 2005, "⚡🌊👦🏛️🗡️"),
    ("Twilight", "Stephenie Meyer", 2005, "🧛✨🍎🌲🐺"),
    ("Divergent", "Veronica Roth", 2011, "5️⃣🏙️👧🔥🚂"),
    ("The Maze Runner", "James Dashner", 2009, "🧱🏃‍♂️🌀🧠🌲"),
    ("The Fault in Our Stars", "John Green", 2012, "⭐💔🚬✈️📖"),
    ("Wonder", "R. J. Palacio", 2012, "👦🧑‍🚀🏫😊💛"),
    ("Diary of a Wimpy Kid", "Jeff Kinney", 2007, "📓👦😬🏫✏️"),
    ("Charlotte's Web", "E. B. White", 1952, "🕷️🕸️🐷✍️🎡"),
    ("Matilda", "Roald Dahl", 1988, "👧📚✨🧠😡"),
    ("Charlie and the Chocolate Factory", "Roald Dahl", 1964, "🍫🎫🏭👦🍬"),
    ("The BFG", "Roald Dahl", 1982, "👧🌙👂💭🎺"),
    ("The Very Hungry Caterpillar", "Eric Carle", 1969, "🐛🍎🍐🍓🦋"),
    ("Where the Wild Things Are", "Maurice Sendak", 1963, "👦🐺⛵👹👑"),
    ("The Cat in the Hat", "Dr. Seuss", 1957, "🐱🎩🌧️🏠🐟"),
    ("Green Eggs and Ham", "Dr. Seuss", 1960, "🥚🟢🍖🙅‍♂️🚂"),
    ("The Little Prince", "Antoine de Saint-Exupéry", 1943, "👦🌹🦊⭐✈️"),
    ("Coraline", "Neil Gaiman", 2002, "👧🚪🔘🐈👀"),
    ("The Giver", "Lois Lowry", 1993, "👦🎨🌈🍎📜"),
    ("Holes", "Louis Sachar", 1998, "🕳️🕳️🕳️🦎👟🏜️"),
    ("A Wrinkle in Time", "Madeleine L'Engle", 1962, "⏳🌀👧👦🌌"),
    ("Bridge to Terabithia", "Katherine Paterson", 1977, "🌉🌲👑👦👧"),
    ("Hatchet", "Gary Paulsen", 1987, "✈️🌲👦🔥🐟"),
    ("The Outsiders", "S. E. Hinton", 1967, "🌅🌟👦👦🏚️"),
    ("Pippi Longstocking", "Astrid Lindgren", 1945, "👧💪🐴🐒🎀"),
    ("Mary Poppins", "P. L. Travers", 1934, "☂️👩💨🎶🏠"),
    ("A Bear Called Paddington", "Michael Bond", 1958, "🐻🧳🍊🎩🚉"),
    ("To Kill a Mockingbird", "Harper Lee", 1960, "🐦⚖️👧🌳🏚️"),
    ("Nineteen Eighty-Four", "George Orwell", 1949, "👁️📺🐀🧠🚫"),
    ("Animal Farm", "George Orwell", 1945, "🐷🐴🐑🚜👑"),
    ("Lord of the Flies", "William Golding", 1954, "🏝️👦👦🐚🐷🔥"),
    ("The Catcher in the Rye", "J. D. Salinger", 1951, "🧢🦆🏙️👦🌾"),
    ("Of Mice and Men", "John Steinbeck", 1937, "🐭👨👨🐰🌾"),
    ("Fahrenheit 451", "Ray Bradbury", 1953, "📚🔥🚒4️⃣5️⃣1️⃣"),
    ("Brave New World", "Aldous Huxley", 1932, "🧪👶🏭💊😊"),
    ("The Old Man and the Sea", "Ernest Hemingway", 1952, "👴🐟🚣🦈🌊"),
    ("Dune", "Frank Herbert", 1965, "🏜️🐛🌶️👦👑"),
]
PER_DAY = 5
FIRST_DAY = date(2026, 12, 1)


def day_number(today=None):
    return ((today or date.today()) - FIRST_DAY).days + 1


def day_books(n):
    """The five books of day n: every book once before any comes back, in a new order each round"""
    per_round = len(BOOKS) // PER_DAY
    rnd, slot = divmod(n - 1, per_round)
    order = list(range(len(BOOKS)))
    random.Random(f"emoji-round-{rnd}").shuffle(order)
    return order[slot * PER_DAY:(slot + 1) * PER_DAY]


def choices(index, n):
    """Six titles to pick from: the right one and five others, always the same for the same day"""
    rng = random.Random(f"emoji-{n}-{index}")
    others = rng.sample([i for i in range(len(BOOKS)) if i != index], 5)
    options = others + [index]
    rng.shuffle(options)
    return [BOOKS[i][0] for i in options]


@puzzles.route("/daily")
def daily():
    count("emoji")
    return render_template("emoji.html", today=day_number(), total=len(BOOKS))


@puzzles.route("/api/emoji/day")
def api_day():
    today = day_number()
    n = request.args.get("n", today, type=int)
    if n < 1 or n > today:
        return jsonify({"error": "that day hasn't come yet"}), 400
    return jsonify({"number": n, "today": today,
                    "puzzles": [{"emojis": BOOKS[i][3], "options": choices(i, n)} for i in day_books(n)]})


@puzzles.route("/api/emoji/next")
def api_next():
    """Endless mode: one random book this reader hasn't had yet (the browser says which ones it has seen)"""
    seen = {int(x) for x in request.args.get("seen", "").split(",") if x.isdigit()}
    left = [i for i in range(len(BOOKS)) if i not in seen] or list(range(len(BOOKS)))
    index = random.choice(left)
    return jsonify({"index": index, "emojis": BOOKS[index][3], "options": choices(index, random.random()),
                    "left": len(left) - 1, "total": len(BOOKS)})


@puzzles.route("/api/emoji/guess", methods=["POST"])
def api_guess():
    """Is it right? A miss gives the next clue; the third miss (or a right answer) shows the book"""
    data = request.get_json(silent=True) or {}
    try:
        tries = int(data.get("tries", 0))
        if "index" in data:                      # endless mode
            index = int(data["index"])
            if not 0 <= index < len(BOOKS):
                raise IndexError
        else:                                    # the five books of the day
            index = day_books(int(data["n"]))[int(data["card"])]
    except (KeyError, ValueError, TypeError, IndexError):
        return jsonify({"error": "bad guess"}), 400
    title, author, year, emojis = BOOKS[index]
    right = data.get("title") == title
    if not right and tries < 2:
        when = f"{-year} BC" if year < 0 else (f"around the year {year}" if year < 1000 else str(year))
        clue = f"first told {when}" if year < 1500 else f"first published in {when}"
        return jsonify({"right": False, "clue": clue if tries == 0 else f"by {author}"})
    found = search_book(title, author)
    return jsonify({"right": right, "points": (3 - tries) if right else 0, "title": title, "author": author, "year": year,
                    "work_id": found["id"] if found else None, "cover": found["cover"] if found else None})
