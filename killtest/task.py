"""The job: messy message -> {"title","day","time"}. Made-up data only, plus the scorer."""
import json, random, re

SYSTEM = ('Turn the message into a calendar entry. Reply with JSON only, like '
          '{"title": "lunch with Ana", "day": "tuesday", "time": "13:00"}. '
          'day is a weekday, "today" or "tomorrow". time is 24-hour HH:MM.')
DAYS = {"monday": ["monday", "mon"], "tuesday": ["tuesday", "tues", "tue"], "wednesday": ["wednesday", "wed"],
        "thursday": ["thursday", "thurs", "thu"], "friday": ["friday", "fri"], "saturday": ["saturday", "sat"],
        "sunday": ["sunday", "sun"], "today": ["today"], "tomorrow": ["tomorrow", "tmrw", "tmr"]}

# Practice and check share NO sentence shape, name or activity.
# activity -> hours that are plausible when am/pm is left out
SPLITS = {
    "practice": {
        "acts": {"dinner": (18, 21), "breakfast": (7, 10), "coffee": (9, 11), "gym": (17, 20), "study session": (14, 18),
                 "movie": (18, 21), "meeting": (13, 17), "haircut": (13, 17), "piano lesson": (15, 18), "brunch": (10, 11)},
        "names": ["Sam", "Priya", "Leo", "Maria", "Tom", "Aisha", "Ben", "Chloe", "Raj", "Nina", "Omar", "Grace"],
        "shapes": ["{a}{w} {d} {t}", "{d} {t} {a}{w}", "hey can we do {a}{w} {d} at {t}?", "dont forget {a}{w} on {d}, {t}",
                   "{a}{w} moved to {d} {t}", "pls add {a}{w} {d} @ {t}", "ok so {d} works, {a}{w} at {t} then",
                   "reminder: {a}{w} {t} {d}"]},
    "check": {
        "acts": {"supper": (18, 21), "yoga": (17, 20), "dentist": (13, 17), "tennis": (15, 18), "book club": (18, 21)},
        "names": ["Kai", "Elena", "Yusuf", "Holly", "Diego", "Mei"],
        "shapes": ["lets say {t} {d} for {a}{w}", "are u free {d}? thinking {a}{w} around {t}",
                   "just booked {a}{w}, its {d} {t}", "{a}{w}?? {d} {t} good for me"]}}

def hours(lo, hi, names): return {n.strip(): (lo, hi) for n in names.split(",")}
# Same job and same number of examples as "practice", but far more variety. Still shares nothing with "check".
SPLITS["varied"] = {
    "acts": {**SPLITS["practice"]["acts"],
        **hours(7, 10, "morning run, school drop off, blood test, farmers market, swim, bike ride, church, standup, garden work, car wash"),
        **hours(9, 11, "job interview, vet appointment, house viewing, bank visit, passport office, dog walk, driving test, pottery class"),
        **hours(13, 17, "physio, eye test, project review, guitar lesson, parent evening prep, client call, museum trip, team sync, oil change, nail appointment, flu shot, chess, tutoring, picnic, budget chat, photo shoot, dress fitting, lab session"),
        **hours(17, 20, "football practice, choir, pub quiz, boxing, spanish class, climbing, band rehearsal, bowling, happy hour, basketball, karaoke, dance class, bbq"),
        **hours(18, 21, "date night, poker, concert, board games, comedy show, video call, theatre, birthday drinks, pizza night, game night, opera")},
    "names": SPLITS["practice"]["names"] + ("Ivy Hugo Zara Felix Anika Marcus Tara Jonas Lucia Dev Freya Hassan Isla Pablo Ruth Kenji Olga Theo Wanda Amir "
        "Bianca Colin Dalia Ethan Fatima Gus Hana Igor Jade Kofi Lena Mateo Noor Oscar Petra Quinn Rosa Stefan Tuan Uma Viktor Wes Ximena Yara Zane "
        "Abdul Britta Carlos Deepa Emeka Finn Greta Hiro Ines Jamal Katya Liam Mona Nikhil Orla Paulo Rhea Sven Tess").split(),
    "shapes": SPLITS["practice"]["shapes"] + ["put {a}{w} in for {d} {t}", "{t} on {d}, {a}{w}", "can you make it {d} at {t}? its {a}{w}", "ive got {a}{w} {d} {t}",
        "{a}{w} - {d} - {t}", "so {a}{w} is happening {d}, {t} sharp", "need to be at {a}{w} by {t} {d}", "how about {d}, {t}, {a}{w}?", "{d}: {a}{w}, {t}",
        "confirmed! {a}{w} {t} {d}", "sorry running behind, {a}{w} is now {d} at {t}", "{a}{w} starts {t} {d}", "block out {d} {t} for me, {a}{w}",
        "mum says {a}{w} is {d} {t}", "yes to {a}{w}! see you {d} {t}", "they changed {a}{w} to {t} on {d}"]}

# Written after the plain program was locked and every model here was trained. New wording, activities and names.
SPLITS["fresh"] = {
    "acts": {**hours(8, 11, "pancakes, canoe trip, x-ray"), **hours(13, 17, "allotment visit, plumber, violin recital, chemistry revision, trampoline park, mortgage appointment"),
             **hours(18, 21, "fireworks, curry, escape room, salsa, stargazing")},
    "names": "Beatriz Callum Dmitri Esme Farid Gwen Hamza Imogen Jorge Keiko Lars Maeve Nadia Otis Pooja Rafael".split(),
    "shapes": ["fancy {a}{w} {d}? say {t}?", "got us tickets, {a}{w} {d} {t}", "any chance of {a}{w} {d} {t}?", "right thats sorted, {a}{w}, {d}, {t}", "{t} {d} still ok for {a}{w}?",
               "meet you there {d} {t} ({a}{w})", "im in for {a}{w} {d}, shall we say {t}", "note to self {a}{w} {t} {d}", "quick one - {a}{w} got pushed to {d} {t}", "would {d} {t} suit you for {a}{w}?"]}

# --- for the self-improving loop ---
# "wild": sentences assembled from parts, so there are thousands of shapes instead of 24.
_OPEN = ["", "", "", "hiya, ", "ok ", "morning! ", "btw ", "fyi ", "oh and ", "just so you know, ", "sorry for the late reply. ", "good news! ", "quick heads up: ", "before i forget, ", "hope youre well. "]
_CORE = ["{a}{w} {d} {t}", "{a}{w} at {t} on {d}", "{d} at {t} is {a}{w}", "we have {a}{w} {d}, {t}", "im doing {a}{w} {d} {t}", "{a}{w} will be {d} from {t}", "lets do {a}{w} {d} at {t}", "ive put {a}{w} down for {d} {t}",
         "they want me at {a}{w} {d} {t}", "{t} {d} for {a}{w}", "its {a}{w} on {d}, {t} start", "you wanted {a}{w}, so {d} at {t}", "remember {a}{w}? its {d} {t}", "ive booked us {a}{w} for {d} {t}", "could you do {d} {t} for {a}{w}"]
_CLOSE = ["", "", "", "!", "?", ", cheers", ". dont be late", " if thats ok", ", cant wait", ". let me know", ", bring a coat", ". ill drive", " as usual", ", see you there", ". call me if not"]
SPLITS["wild"] = {
    "acts": {**SPLITS["varied"]["acts"], **hours(7, 11, "airport run, bird watching, boiler service, playgroup, rowing, coffee tasting"),
        **hours(13, 17, "tax return, sewing circle, council meeting, beach walk, puppy training, recycling trip, maths homework, tea party, guitar repair, sofa delivery"),
        **hours(17, 21, "ramen, quiz league, tapas, jazz night, badminton, book launch, five a side, leaving do, wine tasting, knitting group")},
    "names": SPLITS["varied"]["names"] + "Agnes Bilal Cora Dylan Elif Frank Gita Hector Ines Jun Kira Luca Mabel Neil Odette Piotr Rania Silas Thandi Umar Vera Wyatt Yolanda Zach Annika Boris Celeste Duncan Eshan Freddie".split(),
    "shapes": [o + c + e for o in _OPEN for c in _CORE for e in _CLOSE]}
# "confirm": a winner must also beat its parent here. "exam": opened once, after the whole comparison is over.
SPLITS["confirm"] = {
    "acts": {**hours(8, 11, "sauna, crossfit, mot"), **hours(13, 17, "orthodontist, go karting, notary, garden centre"), **hours(18, 21, "ballet, dumplings, laser tag, improv")},
    "names": "Astrid Benedikt Chidi Dorota Enzo Fiona Gareth Hye Ilse Jerome Kwame Lotte".split(),
    "shapes": ["whats your {d} like? {a}{w} {t} maybe", "im afraid {a}{w} has to be {d} {t}", "{a}{w} got confirmed for {t} {d}", "wanna join {a}{w} {d} {t}", "due at {a}{w} {d}, {t} on the dot",
               "swap to {d} {t} for {a}{w} please", "tickets came!! {a}{w} {t} {d}", "{d} then. {t}. {a}{w}. done", "pencil in {a}{w}, {d} {t}", "is {a}{w} still on {d} {t}"]}
SPLITS["exam"] = {
    "acts": {**hours(8, 11, "chiropractor, kayaking, car boot sale, ultrasound"), **hours(13, 17, "archery, calligraphy, key handover, thesis defence"), **hours(18, 21, "sushi, open mic, ice skating, speed dating, planetarium")},
    "names": "Aoife Bogdan Clementine Darius Eleni Fergus Giulia Hamish Ingrid Joaquin Kamala Leopold Mireille Nkechi Oleg Phoebe".split(),
    "shapes": ["whos up for {a}{w} {d} around {t}", "{a}{w} has moved again, now {t} {d}", "the only slot left for {a}{w} was {d} {t}", "could u cover for me {d}? ive {a}{w} at {t}", "heyyy {a}{w} {d} yeah? {t} works",
               "ur down for {a}{w}, {t}, {d}", "leaving early {d} cos of {a}{w} at {t}", "{d} {t}. thats when {a}{w} is", "mind if we make {a}{w} {d} {t} instead", "just a reminder that {a}{w} takes place {d} at {t}",
               "i said yes to {a}{w} {d} {t}, hope thats fine", "finally got {a}{w} arranged! {t} {d}"]}

def say_time(r, h, m):
    h12, half = (h % 12 or 12), ("am" if h < 12 else "pm")
    mm = f":{m:02d}" if m else ""
    return r.choice([f"{h12}{mm}{half}", f"{h12}{mm} {half}", f"{h12}{mm}", f"{h:02d}:{m:02d}"] + ([f"{h12}ish"] if not m else []))

def make(split, n, seed):
    if split == "select": return make("check", 100, 0) + make("fresh", 150, 0)      # already studied, so only good for choosing
    r, s, out, seen = random.Random(f"{split}-{seed}"), SPLITS[split], [], set()
    while len(out) < n:
        a = r.choice(list(s["acts"])); lo, hi = s["acts"][a]
        h, m = r.randint(lo, hi), r.choice([0, 0, 0, 15, 30, 45])
        d = r.choice(list(DAYS)); name = r.choice(s["names"] + [None] * (len(s["names"]) // 2))
        w = f"{r.choice([' with ', ' w/ ', ' w '])}{name}" if name else ""
        msg = r.choice(s["shapes"]).format(a=a, w=w, d=r.choice(DAYS[d]), t=say_time(r, h, m))
        if r.random() < .4: msg = msg.lower()
        if msg in seen: continue
        seen.add(msg)
        out.append({"message": msg, "answer": {"title": a + (f" with {name}" if name else ""), "day": d, "time": f"{h:02d}:{m:02d}"}})
    return out

def score(text, answer):
    """All three fields must be right. Returns (all_right, {field: right})."""
    bad = {k: False for k in answer}
    m = re.search(r"\{.*?\}", text, re.S)
    try: got = json.loads(m.group(0)) if m else None
    except ValueError: got = None
    if not isinstance(got, dict): return False, bad
    norm = lambda v: re.sub(r"\s+", " ", str(v)).strip().casefold()
    f = {k: norm(got.get(k)) == norm(v) for k, v in answer.items()}
    return all(f.values()), f

SHORT = "Message to calendar entry:"
def write(answer, fmt="json"):
    return json.dumps(answer) if fmt == "json" else " | ".join(answer[k] for k in ("title", "day", "time"))

def to_json(text, fmt="json"):
    """Turn the short answer language back into the normal form, so one scorer judges every version."""
    if fmt == "json": return text
    p = [x.strip() for x in text.strip().split("\n")[0].split("|")]
    return json.dumps(dict(zip(("title", "day", "time"), p))) if len(p) == 3 else ""

def messages(ex, short=False): return [{"role": "system", "content": SHORT if short else SYSTEM}, {"role": "user", "content": ex["message"]}]
