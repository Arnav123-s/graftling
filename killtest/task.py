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

def say_time(r, h, m):
    h12, half = (h % 12 or 12), ("am" if h < 12 else "pm")
    mm = f":{m:02d}" if m else ""
    return r.choice([f"{h12}{mm}{half}", f"{h12}{mm} {half}", f"{h12}{mm}", f"{h:02d}:{m:02d}"] + ([f"{h12}ish"] if not m else []))

def make(split, n, seed):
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
