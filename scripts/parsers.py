"""HTML and JSON parsers for Lake Mendota status, history, and forecast data."""

from __future__ import annotations

from datetime import date, timedelta
from html.parser import HTMLParser
import re

MONTH_MAP = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3, "april": 4, "apr": 4,
    "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7, "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9, "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
}


class _TableParser(HTMLParser):
    """Collect rows of stripped cell text from HTML table elements."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            if any(self._row):
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


class _TextStripper(HTMLParser):
    """Strip HTML tags while ignoring script and style blocks."""

    def __init__(self) -> None:
        super().__init__()
        self._skip = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag in {"script", "style"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._skip > 0:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if self._skip == 0: self.parts.append(data)

def parse_month_day(text: str, start_year: int) -> date | None:
    """Parse a month-day label into a winter date (Aug-Dec use start_year)."""
    cleaned = text.strip().replace(".", "")
    if not cleaned or cleaned in {"-", "--", "\u2013", "\u2014", "N/A", "n/a"}:
        return None
    match = re.match(r"^([A-Za-z]+)\s+(\d{1,2})$", cleaned)
    if not match:
        return None
    month_num = MONTH_MAP.get(match.group(1).lower())
    if month_num is None:
        return None
    year_num = start_year if month_num >= 8 else start_year + 1
    return date(year_num, month_num, int(match.group(2)))


def winter_start_year(winter_label: str) -> int:
    """Extract the starting four-digit year from a winter label such as 1855-56."""
    match = re.match(r"^(\d{4})\s*-\s*\d{2,4}$", winter_label.strip())
    if not match:
        raise ValueError(f"Unrecognized winter label: {winter_label}")
    return int(match.group(1))


def days_after_dec1(target: date, start_year: int) -> int:
    """Return signed day offset relative to 1 December of start_year."""
    return (target - date(start_year, 12, 1)).days


def date_from_dec1(offset_days: float, start_year: int) -> date:
    """Convert a floating offset from 1 December into a rounded calendar date."""
    return date(start_year, 12, 1) + timedelta(days=int(round(offset_days)))


def parse_status(html_text: str) -> dict[str, str | None]:
    """Parse season, state, and state_since for Lake Mendota from status HTML."""
    stripper = _TextStripper()
    stripper.feed(html_text)
    plain = " ".join("".join(stripper.parts).split())
    season_match = re.search(r"\((\d{4})-(\d{4})\s+Season\)", plain)
    if not season_match:
        raise ValueError("Missing season header in status page")
    start_year = int(season_match.group(1))
    season = f"{start_year}-{season_match.group(2)[-2:]}"

    entry_match = re.search(r"Lake\s+Mendota\s*:\s*(.+?)(?=\s+Lake\s+[A-Z]|$)", plain)
    if not entry_match:
        raise ValueError("Missing Lake Mendota entry in status page")
    raw_status = entry_match.group(1).strip().rstrip(".,;")

    if raw_status.lower() == "open":
        return {"season": season, "state": "open", "state_since": None}
    for prefix, state in ((r"Frozen", "frozen"), (r"Open", "thawed")):
        found = re.match(rf"^{prefix}\s+as\s+of\s+([A-Za-z]+\s+\d{{1,2}})$", raw_status, flags=re.I)
        if found:
            since = parse_month_day(found.group(1), start_year)
            if since is None:
                raise ValueError(f"Unparseable {state} date: {raw_status}")
            return {"season": season, "state": state, "state_since": since.isoformat()}
    raise ValueError(f"Unexpected Lake Mendota wording: {raw_status}")


def parse_history(html_text: str) -> list[dict[str, str | int | None]]:
    """Parse Lake Mendota freeze and thaw history rows from climatology HTML."""
    parser = _TableParser()
    parser.feed(html_text)
    target = next((tbl for tbl in parser.tables if tbl and any("Winter" in c for c in tbl[0])), None)
    if target is None:
        raise ValueError("History table not found")

    records: list[dict[str, str | int | None]] = []
    for row in target[1:]:
        if len(row) < 4 or not re.match(r"^\d{4}\s*-\s*\d{2,4}$", row[0].strip()):
            continue
        start_year = winter_start_year(row[0])
        freeze_dt = parse_month_day(row[1], start_year)
        thaw_dt = parse_month_day(row[2], start_year)
        days_raw = row[3].strip()
        records.append({
            "winter": f"{start_year}-{str(start_year + 1)[-2:]}",
            "freeze": freeze_dt.isoformat() if freeze_dt else None,
            "thaw": thaw_dt.isoformat() if thaw_dt else None,
            "days": int(days_raw) if days_raw.isdigit() else None,
        })
    if not records:
        raise ValueError("No valid rows parsed from history table")
    return records


def _short_hhmm(raw: object) -> str | None:
    """Extract HH:MM from an ISO local timestamp such as 2026-12-30T07:28."""
    if not raw:
        return None
    found = re.search(r"(\d{2}:\d{2})$", str(raw).strip())
    return found.group(1) if found else None


def parse_forecast(forecast_json: dict) -> list[dict[str, str | float | int]]:
    """Parse 14-day Open-Meteo daily forecast arrays with optional sunrise and sunset."""
    daily = forecast_json.get("daily", {})
    dates = daily.get("time", [])
    highs = daily.get("temperature_2m_max", [])
    lows = daily.get("temperature_2m_min", [])
    codes = daily.get("weather_code", [])
    sunrises = daily.get("sunrise", [])
    sunsets = daily.get("sunset", [])
    if not dates or not (len(dates) == len(highs) == len(lows) == len(codes)):
        raise ValueError("Forecast JSON missing aligned daily arrays")

    rows: list[dict[str, str | float | int]] = []
    for idx, (iso_day, high_c, low_c, code) in enumerate(zip(dates, highs, lows, codes)):
        if high_c is None or low_c is None or code is None:
            continue
        date.fromisoformat(str(iso_day))
        item: dict[str, str | float | int] = {"date": str(iso_day), "high_c": round(float(high_c), 1), "low_c": round(float(low_c), 1), "code": int(code)}
        sr = _short_hhmm(sunrises[idx]) if idx < len(sunrises) else None
        ss = _short_hhmm(sunsets[idx]) if idx < len(sunsets) else None
        if sr: item["sunrise"] = sr
        if ss: item["sunset"] = ss
        rows.append(item)
    if not rows:
        raise ValueError("Forecast JSON contained no usable daily rows")
    return rows
