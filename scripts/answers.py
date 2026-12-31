"""Write the page's answers from site/data.json so they read without JavaScript."""

from __future__ import annotations

from datetime import date, timedelta
from html import escape
import json
from statistics import median

PAGE_URL = "https://aansensei.dev/mendota/"
PAGE_TITLE = "Is Lake Mendota frozen yet? Today's status and freeze dates since 1855"
PAGE_DESCRIPTION = (
    "Daily ice status, a freeze-date guess, and the recorded freeze and thaw dates of "
    "Lake Mendota in Madison, Wisconsin, since 1855."
)
def _day(iso: str) -> date:
    return date.fromisoformat(iso[:10])


def _long(value: date) -> str:
    return f"{value:%B} {value.day}, {value.year}"


def _short(value: date) -> str:
    return f"{value:%B} {value.day}"


def _start_year(row: dict) -> int:
    return int(str(row["winter"])[:4])


def _offset(row: dict, key: str, month: int) -> int:
    """Days from the first of a month in the winter's starting year to the row's date."""
    year = _start_year(row) + (1 if month < 7 else 0)
    return (_day(row[key]) - date(year, month, 1)).days


def _middle_date(rows: list[dict], key: str, month: int, start_year: int) -> date:
    """Median calendar date of a column, placed in the current winter."""
    year = start_year + (1 if month < 7 else 0)
    return date(year, month, 1) + timedelta(days=round(median(_offset(r, key, month) for r in rows)))


def _fahrenheit(temp_c: float) -> int:
    return int((temp_c * 9 / 5 + 32 + 0.5) // 1)


def status_line(data: dict) -> tuple[str, str]:
    """Return the short answer and the dated sentence shown on the status card."""
    checked = _long(_day(data["checked_at"]))
    if data["state"] == "frozen":
        since = _long(_day(data["state_since"] or data["guess"]["date"]))
        return "Yes. Frozen.", f"Lake Mendota was declared frozen over on {since}."
    if data["state"] == "thawed":
        return "Thawed.", f"Lake Mendota had thawed as of {checked}."
    return "Not yet.", f"Lake Mendota was open as of {checked}."


def _season_sections(data: dict) -> list[tuple[str, list[tuple[str, str]]]]:
    """Return the question groups, each a title and its questions with answers."""
    state = data["state"]
    frozen = state == "frozen"
    thawed = state == "thawed"
    today = _day(data["checked_at"])
    checked = _long(today)
    guess = data["guess"]
    start_year = int(str(data["season"])[:4])
    past = [row for row in data["past"] if row.get("freeze")]
    earlier = [row for row in past if _start_year(row) < start_year]
    thaws = [row for row in past if row.get("thaw")]
    timed = [row for row in earlier if isinstance(row.get("days"), int)]
    last_30 = past[-30:]
    usual = _middle_date(last_30, "freeze", 12, start_year)
    first_usual = _middle_date(past[:30], "freeze", 12, start_year)
    months = [_day(row["freeze"]).month for row in last_30]
    earliest = min(past, key=lambda r: _offset(r, "freeze", 12))
    latest = max(past, key=lambda r: _offset(r, "freeze", 12))
    longest = max(timed, key=lambda r: r["days"])
    shortest = min(timed, key=lambda r: r["days"])
    first_thaw = min(thaws, key=lambda r: _offset(r, "thaw", 3))
    last_thaw = max(thaws, key=lambda r: _offset(r, "thaw", 3))
    previous = earlier[-1]
    previous_thaw = [row for row in earlier if row.get("thaw")][-1]
    early_days = round(sum(r["days"] for r in timed[:30]) / len(timed[:30]))
    late_days = round(sum(r["days"] for r in timed[-30:]) / len(timed[-30:]))
    decade_days = round(sum(r["days"] for r in timed[-10:]) / len(timed[-10:]))
    usual_thaw = _middle_date(thaws[-30:], "thaw", 3, start_year)
    since = _long(_day(data["state_since"] or guess["date"])) if frozen else ""
    miss = round(float(guess["typical_miss_days"]))
    guessed = _long(_day(guess["date"]))
    deep = (
        "Mendota is deep, so the whole lake has to cool to about 39 °F before the surface can freeze, "
        "and wind keeps breaking up new ice."
    )

    if frozen:
        now = f"Yes. Lake Mendota was declared frozen over on {since}. That does not mean the ice is safe."
        when = week = f"It is already frozen. It was declared frozen over on {since}."
        why = f"It has. Lake Mendota was declared frozen over on {since}."
    elif thawed:
        now = f"It froze and has since thawed. Lake Mendota was open again as of {checked}."
        when = week = "It already froze this winter and has since thawed."
        why = "It did freeze this winter, and has since thawed."
    else:
        now = f"Not yet. Lake Mendota was open as of {checked}."
        if guess["rule"] == "still_open":
            when = (
                "The lake is still open past the first guess. Among recent winters that were still open on this day, "
                f"the middle freeze date is {guessed}, and half froze between {_long(_day(guess['low']))} "
                f"and {_long(_day(guess['high']))}."
            )
        else:
            when = (
                f"The current guess is {guessed}, with a range of {_long(_day(guess['low']))} "
                f"to {_long(_day(guess['high']))}."
            )
        week = f"This page does not forecast a freeze for a single week. The current guess is {guessed}."
        ahead = [row for row in data.get("forecast", []) if today <= _day(row["date"]) < today + timedelta(days=7)]
        if ahead:
            highs = [_fahrenheit(row["high_c"]) for row in ahead]
            lows = [_fahrenheit(row["low_c"]) for row in ahead]
            week += (
                f" As of {checked}, the next {len(ahead)} days in Madison have forecast highs from "
                f"{min(highs)} to {max(highs)} °F and lows from {min(lows)} to {max(lows)} °F."
            )
        why = deep
        if today < usual:
            why += f" It is also still earlier than {_short(usual)}, the middle freeze date of the last 30 winters."

    now_row = next((row for row in data.get("forecast", []) if _day(row["date"]) == today), None)
    weather = (
        f"The forecast for {checked} is a high of {_fahrenheit(now_row['high_c'])} °F and a low of "
        f"{_fahrenheit(now_row['low_c'])} °F in Madison, from Open-Meteo."
        if now_row
        else "This page has no forecast for today."
    )
    latest_text = f"The latest main freeze on record was {_long(_day(latest['freeze']))}."
    if latest["winter"] == "2001-02":
        latest_text += " That winter the lake had also frozen from January 2 to 12, 2002, and opened again."

    return [
        ("Right now", [
            ("Is Lake Mendota frozen yet?", now),
            (
                "Is the lake by UW-Madison frozen?",
                "The lake beside the University of Wisconsin-Madison, Memorial Union and the Terrace is Lake Mendota. "
                f"{status_line(data)[1]} The status covers the lake as a whole, not any one shore.",
            ),
            ("What is the temperature in Madison today?", weather),
            (
                "What does frozen mean on this page?",
                "It means the lake was declared frozen over. It does not mean the ice is safe.",
            ),
            (
                "Where does the ice status come from?",
                "It is copied once a day from the Wisconsin State Climatology Office, last on "
                f"{checked}. It can be late or wrong, and their page is the source to trust.",
            ),
        ]),
        ("This winter", [
            ("When will Lake Mendota freeze this winter?", when),
            ("Could Lake Mendota freeze this week?", week),
            ("Why has Lake Mendota not frozen yet?", why),
            (
                "How is the freeze date guess made?",
                "It fits a line to past freeze dates using average Madison temperatures from November and early December, "
                "starting with the 1941 winter. Before December 15 it uses the middle freeze date of the last 30 winters.",
            ),
            (
                "How accurate is the freeze date guess?",
                f"In tests on past winters it missed by about {miss} days on average. It is a hobby estimate.",
            ),
        ]),
        ("Freeze dates", [
            (
                "When does Lake Mendota usually freeze?",
                f"Over the last 30 winters on record the middle date of the main freeze was {_short(usual)}.",
            ),
            (
                "Does Lake Mendota freeze in December?",
                f"Sometimes. {months.count(12)} of the last 30 winters on record had their main freeze in December.",
            ),
            (
                "Does Lake Mendota freeze in January?",
                f"Often. {months.count(1)} of the last 30 winters on record had their main freeze in January.",
            ),
            (
                "When did Lake Mendota freeze last winter?",
                f"In the {previous['winter']} winter its main freeze was on {_long(_day(previous['freeze']))}.",
            ),
            (
                "Can Lake Mendota freeze twice in one winter?",
                "Yes. In the 2001-02 winter it froze on January 2, opened again on January 12, and froze once more on March 4.",
            ),
        ]),
        ("Thaw and ice season", [
            (
                "When does Lake Mendota thaw?",
                f"Over the last 30 winters with a thaw date, the middle thaw date was {_short(usual_thaw)}.",
            ),
            (
                "When did Lake Mendota thaw last winter?",
                f"In the {previous_thaw['winter']} winter it thawed on {_long(_day(previous_thaw['thaw']))}.",
            ),
            (
                "How long does Lake Mendota stay frozen?",
                f"The last 30 winters on record averaged {late_days} days of ice.",
            ),
            ("What is the earliest thaw on record?", f"The earliest thaw after a main freeze was on {_long(_day(first_thaw['thaw']))}."),
            ("What is the latest thaw on record?", f"The latest thaw after a main freeze was on {_long(_day(last_thaw['thaw']))}."),
        ]),
        ("Records", [
            ("What is the earliest freeze on record?", f"{_long(_day(earliest['freeze']))}."),
            ("What is the latest freeze on record?", latest_text),
            (
                "What is the longest ice season on record?",
                f"{longest['days']} days, in the {longest['winter']} winter.",
            ),
            (
                "What is the shortest ice season on record?",
                f"{shortest['days']} days, in the {shortest['winter']} winter.",
            ),
            (
                "How far back do the ice records go?",
                f"The record used here starts with the {past[0]['winter']} winter and has {len(past)} winters "
                "with a freeze date.",
            ),
        ]),
        ("Change over time", [
            (
                "Is Lake Mendota freezing later than it used to?",
                f"{'Yes' if usual > first_usual else 'No'}. The middle freeze date was {_short(first_usual)} over the first "
                f"30 winters on record and {_short(usual)} over the last 30.",
            ),
            (
                "Are the ice seasons getting shorter?",
                f"{'Yes' if late_days < early_days else 'No'}. The first 30 winters on record averaged {early_days} days "
                f"of ice and the last 30 averaged {late_days}.",
            ),
            (
                "How much ice have the last ten winters had?",
                f"The last 10 winters on record averaged {decade_days} days of ice.",
            ),
            ("Why does Lake Mendota freeze so late?", deep),
            (
                "Where can I see every freeze date?",
                "On this page, in the chart and table under Every winter since 1855. The dates come from the "
                "Wisconsin State Climatology Office.",
            ),
        ]),
    ]


def build_answers(data: dict) -> list[tuple[str, str]]:
    """Return every question with its answer, in page order."""
    return [pair for _, pairs in _season_sections(data) for pair in pairs]


def questions_html(data: dict) -> str:
    """Return one closed block per group, with its questions and answers in the page text."""
    blocks = []
    for title, pairs in _season_sections(data):
        rows = "".join(f"<h4>{escape(q)}</h4><p>{escape(a)}</p>" for q, a in pairs)
        blocks.append(
            f'            <details class="question"><summary><h3>{escape(title)}</h3></summary>'
            f'<div class="answers">{rows}</div></details>'
        )
    return "\n".join(blocks)


def json_ld(data: dict) -> str:
    """Return the WebPage and FAQPage description of the page."""
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "url": PAGE_URL,
                "name": PAGE_TITLE,
                "description": PAGE_DESCRIPTION,
                "inLanguage": "en",
                "dateModified": data["checked_at"],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": question,
                        "acceptedAnswer": {"@type": "Answer", "text": answer},
                    }
                    for question, answer in build_answers(data)
                ],
            },
        ],
    }
    return json.dumps(graph, ensure_ascii=False).replace("<", "\\u003c")


def fill(template: str, data: dict) -> str:
    """Replace the answer slots of the page template."""
    short, dated = status_line(data)
    slots = {
        "{{answer}}": escape(short),
        "{{answer-date}}": escape(dated),
        "{{title}}": escape(PAGE_TITLE),
        "{{description}}": escape(PAGE_DESCRIPTION),
        "{{url}}": PAGE_URL,
        "{{questions}}": questions_html(data),
        "{{jsonld}}": json_ld(data),
    }
    for slot, value in slots.items():
        template = template.replace(slot, value)
    return template
