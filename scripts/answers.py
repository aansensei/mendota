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


def build_answers(data: dict) -> list[str]:
    """Return the ten answers in the order of src/questions.json."""
    state = data["state"]
    frozen = state == "frozen"
    thawed = state == "thawed"
    today = _day(data["checked_at"])
    checked = _long(today)
    guess = data["guess"]
    start_year = int(str(data["season"])[:4])
    past = [row for row in data["past"] if row.get("freeze")]
    thaws = [row for row in past if row.get("thaw")]
    timed = [row for row in past if isinstance(row.get("days"), int)]
    last_30 = past[-30:]
    usual = _middle_date(last_30, "freeze", 12, start_year)
    months = [_day(row["freeze"]).month for row in last_30]
    earliest = min(past, key=lambda r: _offset(r, "freeze", 12))
    latest = max(past, key=lambda r: _offset(r, "freeze", 12))
    longest = max(timed, key=lambda r: r["days"])
    shortest = min(timed, key=lambda r: r["days"])
    early_days = round(sum(r["days"] for r in timed[:30]) / len(timed[:30]))
    late_days = round(sum(r["days"] for r in timed[-30:]) / len(timed[-30:]))
    since = _long(_day(data["state_since"] or guess["date"])) if frozen else ""
    low, high = _day(guess["low"]), _day(guess["high"])
    miss = round(float(guess["typical_miss_days"]))

    if frozen:
        now = f"Yes. Lake Mendota was declared frozen over on {since}. That does not mean the ice is safe."
        water = f"No. It was declared frozen over on {since}."
        when = f"It froze this winter on {since}."
        week = f"It is already frozen. It was declared frozen over on {since}."
        why = f"It has. Lake Mendota was declared frozen over on {since}."
    elif thawed:
        now = f"It froze and has since thawed. Lake Mendota was open again as of {checked}."
        water = f"Yes. It froze this winter and had thawed by {checked}."
        when = "It already froze this winter and has since thawed."
        week = "It has already frozen and thawed this winter."
        why = "It did freeze this winter, and has since thawed."
    else:
        now = f"Not yet. Lake Mendota was open as of {checked}."
        water = f"Yes. As of {checked} the Wisconsin State Climatology Office listed Lake Mendota as open."
        if guess["rule"] == "still_open":
            when = (
                f"The lake is still open past the first guess. Among recent winters that were still open on this day, "
                f"the middle freeze date is {_long(_day(guess['date']))}, and half froze between {_long(low)} and {_long(high)}."
            )
        else:
            when = (
                f"The current guess is {_long(_day(guess['date']))}, with a range of {_long(low)} to {_long(high)}. "
                f"In tests on past winters the guess missed by about {miss} days on average."
            )
        ahead = [row for row in data.get("forecast", []) if today <= _day(row["date"]) < today + timedelta(days=7)]
        week = f"This page does not forecast a freeze for a single week. The current guess is {_long(_day(guess['date']))}."
        if ahead:
            highs = [_fahrenheit(row["high_c"]) for row in ahead]
            lows = [_fahrenheit(row["low_c"]) for row in ahead]
            week += (
                f" As of {checked}, the next {len(ahead)} days in Madison are forecast to have highs from "
                f"{min(highs)} to {max(highs)} °F and lows from {min(lows)} to {max(lows)} °F."
            )
        why = (
            "Mendota is deep, so the whole lake has to cool to about 39 °F before the surface can freeze, "
            "and wind keeps breaking up new ice."
        )
        if today < usual:
            why += f" It is also still earlier than {_short(usual)}, the middle freeze date of the last 30 winters."
    why += (
        f" Ice seasons have become shorter: the last 30 winters on record averaged {late_days} days of ice, "
        f"against {early_days} days for the first 30."
        if late_days < early_days
        else f" The last 30 winters on record averaged {late_days} days of ice, and the first 30 averaged {early_days}."
    )

    usually = f"Over the last 30 winters on record the middle date of the main freeze was {_short(usual)}. "
    usually += f"Of those winters, {months.count(12)} froze in December and {months.count(1)} in January."
    history = (
        f"This page shows the freeze dates of {len(past)} winters, from {past[0]['winter']} to {past[-1]['winter']}, "
        "as recorded by the Wisconsin State Climatology Office, in a chart and a table."
    )
    records = (
        f"Counting the main freeze of each winter, the earliest on record was {_long(_day(earliest['freeze']))} "
        f"and the latest was {_long(_day(latest['freeze']))}. The longest ice season lasted {longest['days']} days ({longest['winter']}) "
        f"and the shortest {shortest['days']} days ({shortest['winter']})."
    )
    if latest["winter"] == "2001-02":
        records += " That winter the lake had also frozen from January 2 to 12, 2002, and opened again."
    thaw = f"Over the last 30 winters with a thaw date, the middle thaw date was {_short(_middle_date(thaws[-30:], 'thaw', 3, start_year))}. "
    thaw += f"In the {thaws[-1]['winter']} winter it thawed on {_long(_day(thaws[-1]['thaw']))}."
    campus = (
        "The lake beside the University of Wisconsin-Madison, Memorial Union and the Terrace is Lake Mendota. "
        f"{status_line(data)[1]} The status covers the lake as a whole, not any one shore."
    )
    return [now, water, when, usually, history, records, thaw, why, week, campus]


def questions_html(questions: list[dict], answers: list[str]) -> str:
    """Return the visible question blocks."""
    blocks = []
    for item, answer in zip(questions, answers, strict=True):
        also = "".join(f"<li>{escape(phrase)}</li>" for phrase in item["also"])
        blocks.append(
            f'          <div class="question">\n'
            f"            <h3>{escape(item['question'])}</h3>\n"
            f"            <p>{escape(answer)}</p>\n"
            f"            <details><summary>Also searched as</summary><ul>{also}</ul></details>\n"
            f"          </div>"
        )
    return "\n".join(blocks)


def json_ld(data: dict, questions: list[dict], answers: list[str]) -> str:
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
                        "name": item["question"],
                        "acceptedAnswer": {"@type": "Answer", "text": answer},
                    }
                    for item, answer in zip(questions, answers, strict=True)
                ],
            },
        ],
    }
    return json.dumps(graph, ensure_ascii=False).replace("<", "\\u003c")


def fill(template: str, data: dict, questions: list[dict]) -> str:
    """Replace the answer slots of the page template."""
    answers = build_answers(data)
    short, dated = status_line(data)
    slots = {
        "{{answer}}": escape(short),
        "{{answer-date}}": escape(dated),
        "{{title}}": escape(PAGE_TITLE),
        "{{description}}": escape(PAGE_DESCRIPTION),
        "{{url}}": PAGE_URL,
        "{{questions}}": questions_html(questions, answers),
        "{{jsonld}}": json_ld(data, questions, answers),
    }
    for slot, value in slots.items():
        template = template.replace(slot, value)
    return template
