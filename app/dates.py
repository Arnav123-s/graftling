"""Read dates people write or say. Plain rules, no AI. The model only ever learned days such as "friday", so each date is swapped for a day word it knows,
and the real date is worked out here. Anything with two fair readings is marked, never quietly chosen."""
import calendar, datetime as dt, re
MONTHS = {w: i for i, n in enumerate(calendar.month_name) if i for w in (n.lower(), n[:3].lower())} | {"sept": 9}
ONES = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
FIRSTS = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split()
COUNT = {w: i for i, w in enumerate(ONES, 1)} | {"twenty": 20, "thirty": 30, "thirty one": 31} | {f"twenty {w}": 20 + i for i, w in enumerate(ONES[:9], 1)}
NTH = {w: i for i, w in enumerate(FIRSTS, 1)} | {"twelveth": 12, "thirtieth": 30, "thirty first": 31} | {f"twenty {w}": 20 + i for i, w in enumerate(FIRSTS[:9], 1)}
def any_of(words): return "(?:" + "|".join(re.escape(w).replace(r"\ ", "[ -]") for w in sorted(words, key=len, reverse=True)) + ")"
TEENS = {w: i for i, w in enumerate(ONES, 1) if i >= 10} | {w: i for w, i in COUNT.items() if w.startswith("twenty")}
YEAR = rf"(?:,? (?:of )?(?P<y>20\d\d|two thousand(?: and)? {any_of(COUNT)}|twenty {any_of(TEENS)})\b(?! ?[ap]\.?m))?"
NOT_TIME = rf"(?!\d|[:.]\d|(?: {any_of(COUNT)})? ?[ap]\.? ?m\b| o['\u2019 ]? ?clock| thousand\b| hundred\b| {any_of(TEENS)}\b(?! ?[ap]\.?m))"          # "june 5pm" is a time, not the 5th of June
M, NUM = rf"(?P<m>{any_of(MONTHS)})\b\.?", r"\d{1,2}"
TH = rf"(?:{any_of(NTH)}|{NUM}(?:st|nd|rd|th))\b"
RULES = [("iso", r"\b(?P<y>20\d\d)-(?P<m>\d\d)-(?P<d>\d\d)\b"),
    ("slash", r"(?<![\d/])(?P<a>\d{1,2})/(?P<b>\d{1,2})(?:/(?P<y>20\d\d|\d\d))?(?![\d/])(?! ?(?:hours?|days?|hrs?|price|off)\b)"),
    ("month", rf"\b{M} (?:the )?(?P<d>{TH}|{any_of(COUNT)}\b{NOT_TIME}|{NUM}{NOT_TIME}){YEAR}"),
    ("month", rf"(?<![\d:.])\b(?:the )?(?P<d>{TH}) (?:day )?(?:of )?{M}{YEAR}"),
    ("month", rf"(?<![\d:.])(?<!\bat )\b(?P<d>{any_of(COUNT)}|{NUM}) (?:of )?{M}(?! (?:be|not|work|need|have|want)\b){YEAR}"),
    ("nth", rf"\b(?:the )?(?P<d>{TH}) of (?P<which>this|the|next|every|each) month\b"),
    ("nth", rf"\b(?:on )?the (?P<d>{TH})(?=\s*(?:$|[,.!?;)]|(?:at|from|for|with|in the|and|to|till|until|about|around|please|noon|midday)\b|\d))"),
    ("nth", rf"\bon (?P<d>{TH})(?=\s*(?:$|[,.!?;)]|(?:at|from|for|with|in the|please)\b|\d))"),
    ("after", r"\b(?:the )?day after tomorrow\b"),
    ("ahead", rf"\bin (?P<n>an?|{any_of(COUNT)}|{NUM}) (?P<unit>day|week)s?(?:['\u2019]? time| from (?:now|today))?\b"),
    ("ahead", rf"(?<!\band )\b(?P<n>an?|{any_of(COUNT)}|{NUM}) (?P<unit>day|week)s? from (?:now|today)\b")]

def day_on(y, m, d):
    try: return dt.date(y, m, d)
    except ValueError: return None
def number(s, words): s = s.lower().replace("-", " "); return words.get(s) or int(re.match(r"\d+", s).group())
def year(s):
    if not s: return None
    s = s.lower()
    if s.isdigit(): return int(s) + 2000 * (len(s) < 4)
    return 2000 + COUNT[re.sub(r"^two thousand(?: and)? |^twenty ", "", s)]

def possible(kind, x, today):
    """Every date the words could mean, likeliest first."""
    g = x.groupdict()
    if kind == "after": return [today + dt.timedelta(2)]
    if kind == "ahead": return [today + dt.timedelta((1 if g["n"].lower() in ("a", "an") else number(g["n"], COUNT)) * (7 if g["unit"].lower() == "week" else 1))]
    if kind == "nth":
        d, k = number(g["d"], NTH), g.get("which"); months = [divmod(today.year * 12 + today.month - 1 + i, 12) for i in range(14)]
        if k == "next": months = months[1:2]
        elif k == "this": months = months[:1]
        return [z for y, m in months if (z := day_on(y, m + 1, d)) and z >= today][:2]
    if kind == "slash":
        a, b, y = int(g["a"]), int(g["b"]), year(g["y"]); pairs = dict.fromkeys([(b, a), (a, b)])
        if (a, b) == (24, 7) and not y: return []
        return [z for m, d in pairs if (z := coming(y, m, d, today))]
    m = int(g["m"]) if kind == "iso" else MONTHS[g["m"].lower()]; z = coming(year(g["y"]), m, number(g["d"], NTH | COUNT), today)
    return [z] if z else []
def coming(y, m, d, today):
    """This date in the year given, or the next time it comes round."""
    if y: return day_on(y, m, d)
    return next((z for i in range(9) if (z := day_on(today.year + i, m, d)) and z >= today), None)

def read_dates(message, today, day_words):
    """-> (the message with each date swapped for a day word the model knows, what was found: date, unsure, repeat, whether the repeat should end; or None if there was nothing to do)"""
    names = {w: d for w, d in day_words.items() if d not in ("today", "tomorrow")}; week = "monday tuesday wednesday thursday friday saturday sunday".split()
    W = rf"(?P<w>{any_of(names)})"; text, repeat, unsure, touched = message, "", False, False
    def see(rule, put):
        nonlocal text, touched; new = re.sub(rule, put, text, flags=re.I); touched |= new != text; text = new
    # repeats: "every tuesday", "every other friday", "mondays", "every month"
    def every(x):
        nonlocal repeat; repeat = "fortnightly" if x["o"] else "weekly"; return x["w"]
    see(rf"\b(?:every|each) (?P<o>other |second |2nd )?{W}s?\b", every)
    see(rf"(?<=\bnext )(?P<o>(?!))?(?P<n>{any_of(COUNT)}|{NUM}) {W}(?<=day)s\b", lambda x: x["n"] + " " + every(x))
    see(rf"(?<=\bon )(?P<o>(?!))?{W}(?<=day)s\b(?!['\u2019])|(?<=\bfor ){W.replace('?P<w>', '?P<v>')}(?<=day)s\b|(?<!\bnext )\b{W.replace('?P<w>', '?P<z>')}(?<=day)s\b(?=\s*(?:$|[,.!?]|\d|(?:at|from|and|only)\b))", lambda x: every({"o": None, "w": x["w"] or x["v"] or x["z"]}))
    see(rf"\b{W}(?<=day)s\b(?!['\u2019])", lambda x: x["w"])                                       # "mondays meeting" is monday's
    def often(x):
        nonlocal repeat; o, unit = x["o"], x["u"].lower()
        if o and unit != "week": return x[0]
        repeat = "fortnightly" if o else {"day": "daily", "weekday": "weekdays", "week": "weekly", "month": "monthly", "year": "yearly"}[unit]; return ""
    see(r"\bdaily\b(?=\s*(?:$|[,.!?]|at\b|\d))", lambda x: often({"o": None, "u": "day"}))
    see(r"(?<!\bof )\b(?:every|each) ?(?P<o>other |second |two |2 )?(?P<u>weekday|day|week|month|year)s?\b", often)
    left = re.search(rf"\b(?:every|each) (?:{any_of(NTH)}|{any_of(COUNT)}|{NUM}|last|other)\b", text, re.I) or repeat == "fortnightly" and re.search(r"day of (?:the|every|each) month\b", message, re.I)     # "every first monday", "every three weeks": too much for us
    # "next friday" has two readings when friday is still to come this week; "friday next week" doesn't
    first = None
    def next_week(x):
        nonlocal first; d = today + dt.timedelta(7 - today.weekday() + week.index(names[x["w"].lower()])); first = first or d; return x["w"]
    see(rf"\bnext week(?: on)? {W}\b|\b{W.replace('?P<w>', '?P<v>')} next week\b", lambda x: next_week({"w": x["w"] or x["v"]}))
    def next_day(x):
        nonlocal unsure; unsure |= week.index(names[x["w"].lower()]) > today.weekday(); return next_week(x)
    see(rf"\bnext {W}\b", next_day)
    # real dates
    found = []
    for kind, rule in RULES:
        def swap(x, kind=kind):
            z = possible(kind, x, today)
            if not z: return x[0]
            found.append((z, kind, re.search(r"\b(?:until|till|before|after|every|each|through|by)\s*$", text[:x.start()], re.I), x[0])); return "\x00"
        new = re.sub(rule, swap, text, flags=re.I); touched |= new != text; text = new
    if not touched and not left: return message, None
    said = [day_words[w] for w in re.findall(r"\w+", text.casefold()) if w in day_words]; date = first
    if found:
        fits = lambda z: all((z == today + dt.timedelta(s == "tomorrow")) if s in ("today", "tomorrow") else z.weekday() == week.index(s) for s in said)
        z, kind, near, where = found[0]; good = [q for q in z if fits(q)]; date = (good or z)[0]
        if near and near[0].strip().lower() in ("every", "each") and kind == "month": repeat, near = "yearly", None; text = re.sub(r"\b(?:every|each)\s*\x00", "\x00", text, flags=re.I)
        unsure |= bool(near and near[0].strip().lower() not in ("every", "each")) or not good or any(q[0] != date and date not in q[0] for q in found[1:]) or (kind == "slash" and len(good) > 1) or not today <= date <= today + dt.timedelta(300)
        if kind == "nth" and (re.search(r"\b(?:every|each) month", where, re.I) or near and near[0].strip().lower() in ("every", "each")): repeat = "monthly"; text = re.sub(r"\b(?:every|each)\s*\x00", "\x00", text, flags=re.I)
        if near and said and near[0].strip().lower() in ("until", "till", "through"): date = first      # "every friday until march fifth" starts on friday
        stand_in = "" if said else "friday"; text = re.sub(r"\b(?:on|for|in) \x00", "\x00", text, flags=re.I) if said else text
        text = text.replace("\x00", stand_in, 1).replace("\x00", "")
    unsure |= bool(left and (repeat != "monthly" or "day of" in left[0])) or bool(date and re.search(r"\b(?:day|days|night|week|month) before\b", message, re.I))
    ends = repeat and re.search(rf"\b(?:until|till|through|this week|this month|in {any_of(MONTHS)}|(?:next|for) (?:the )?(?:next )?(?:{any_of(COUNT)}|{NUM}) (?:days|weeks|months|times|{any_of(names)}s?))\b", message, re.I)   # we can't write an end date yet
    return re.sub(r"\s+", " ", text).strip(" ,"), {"date": date.isoformat() if date else "", "unsure": unsure, "repeat": repeat, "ends": bool(ends)}
