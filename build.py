"""Build the one-page dashboard (site/index.html) from the Plotly figures saved by notebooks 06 and 07.

Usage: python build.py [figures_dir]   (default: figures/)

The figures come from the Colab run on the frozen data (data/dashboard/figures/ on Drive).
Chart titles and subtitles are moved out of each figure into the HTML, so they wrap on a phone.
"""
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
FIGS_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "figures"
SITE = ROOT / "site"
PLOTLY_JS = "plotly-2.35.2.min.js"
FROZEN = "20 November 2026"

# Page order follows wireframe v2: questions first, exploring last.
SECTIONS = [
    ("q1", "Q1", "Sunset", "&#9790;", "Do I play worse after sunset?",
     "The main question. Same evening hours, dark against light, so the clock is held fixed.",
     ["story2_dark_vs_light", "story3_rating_daylight"]),
    ("q2", "Q2", "Grey days", "&#9729;&#xFE0E;", "Do grey days change how I play?",
     "Rain, grey and brighter days, from Aberdeen's daily weather.",
     ["story4_grey_days"]),
    ("q3", "Q3", "Tilt", "&#9818;", "Does a loss make my next game worse?",
     "Tilt: how I do straight after one, two or three losses in a row.",
     ["story5_tilt"]),
    ("q4", "Q4", "Opponents", "&#9822;&#xFE0E;", "Does it matter if my opponent is in daylight?",
     "Each opponent's light comes from sunset at their country's capital.",
     ["story7_light_mismatch", "story8_opponent_map"]),
    ("explore", "Explore", "Explore", "&#9820;", "When and what I play",
     "Context for the questions above. Hover for details.",
     ["story6_hour_weekday", "story9_openings_sankey"]),
]
# Q3's king is drawn tipped over, the chess sign for resigning.
TIPPED = {"q3"}

# Multi-panel charts scroll sideways on a phone instead of shrinking past readability.
WIDE = {"story2_dark_vs_light", "story4_grey_days", "story5_tilt", "story6_hour_weekday", "story9_openings_sankey"}
STORY_NO = {"story2": 2, "story3": 3, "story4": 4, "story5": 5, "story6": 6, "story7": 7, "story8": 8, "story9": 9}
# Strings that must never reach the public page (third-party data, raw identifiers).
FORBIDDEN = ["opp_id", "uuid", "\"url\"", "chess.com/game", "[Event ", "pgn"]
TITLE = re.compile(r"^<b>(?P<title>.*?)</b><br><span[^>]*>(?P<sub>.*)</span>$", re.S)


def load_figure(name):
    path = FIGS_DIR / f"{name}.json"
    fig = json.loads(path.read_text())
    if "data" not in fig or "layout" not in fig:
        raise ValueError(f"{path} is not a Plotly figure")
    text = fig["layout"].get("title", {}).get("text", "")
    m = TITLE.match(text)
    if not m:
        raise ValueError(f"{name}: title not in the '<b>title</b><br><span>subtitle</span>' form")
    fig["layout"].pop("title")
    margin = fig["layout"].setdefault("margin", {})
    has_menu = bool(fig["layout"].get("updatemenus"))
    margin["t"] = 90 if has_menu else 40  # room for the dropdown and subplot titles only
    legend_per_filter(fig)
    return fig, m["title"], m["sub"]


def legend_per_filter(fig):
    """Give every dropdown option its own legend entries.

    Plotly leaves hidden traces out of the legend, so if only the first option's traces carry
    showlegend, the legend disappears when another option is picked. For each option, the first
    visible trace of each legend group that has an entry anywhere gets showlegend, the rest don't.
    """
    data = fig["data"]
    shown = {t.get("legendgroup") for t in data if t.get("showlegend") and t.get("legendgroup")}
    for menu in fig["layout"].get("updatemenus", []):
        for button in menu.get("buttons", []):
            visible = button.get("args", [{}])[0].get("visible")
            if not isinstance(visible, list) or len(visible) != len(data):
                continue
            seen = set()
            for trace, on in zip(data, visible):
                group = trace.get("legendgroup")
                if group not in shown or on is not True:
                    continue
                trace["showlegend"] = group not in seen
                seen.add(group)


def card(name, title, sub):
    no = STORY_NO[name.split("_")[0]]
    wide = name in WIDE
    return (f'<article class="card{" wide" if wide else ""}" aria-labelledby="t-{name}">\n'
            f'  <p class="story-no">story #{no}</p>\n'
            f'  <h3 id="t-{name}">{html.escape(title)}</h3>\n'
            f'  <p class="read">{html.escape(sub)}</p>\n'
            + ('  <p class="swipe">swipe sideways to see the whole chart &rarr;</p>\n' if wide else "")
            + f'  <div class="scroll"><div class="chart" id="{name}" role="img" '
            f'aria-label="{html.escape(title)}. {html.escape(sub)}"></div></div>\n'
            f'</article>')


def facts(figs):
    """Numbers for the hero, read from the figures so they can't drift from the charts."""
    sankey = figs["story9_openings_sankey"]["data"][0]
    labels = sankey["node"]["label"]
    colour_nodes = {i for i, l in enumerate(labels) if l.startswith("As ")}
    games = sum(v for s, v in zip(sankey["link"]["source"], sankey["link"]["value"]) if s in colour_nodes)
    daylight = next(t for t in figs["story3_rating_daylight"]["data"] if t.get("name") == "Daylight")
    first, last = (date.fromisoformat(str(d)[:10]) for d in (daylight["x"][0], daylight["x"][-1]))
    countries = len(figs["story8_opponent_map"]["data"][0]["locations"])
    return games, f"{first:%b %Y} to {last:%b %Y}", countries


def clock(headline):
    """Dark and light win rates for the chess clock, read from the headline sentence."""
    pcts = re.findall(r"(\d+(?:\.\d+)?%)", headline["sentence"])
    ns = re.findall(r"([\d,]+) (?:dark|daylight)", headline["n"])
    s = headline["sentence"]
    if len(pcts) != 2 or len(ns) != 2 or not 0 <= s.index("dark") < s.index("light"):
        raise ValueError("headline sentence and n must give the dark figure first, then the light one")
    return {"C_DARK": pcts[0], "C_LIGHT": pcts[1], "C_DARK_N": ns[0], "C_LIGHT_N": ns[1]}


def main():
    headline = json.loads((FIGS_DIR / "story1_headline.json").read_text())
    figs, nav, sections = {}, [], []
    for move, (sid, short, label, glyph, question, note, names) in enumerate(SECTIONS, 1):
        cards = []
        for name in names:
            fig, title, sub = load_figure(name)
            figs[name] = fig
            cards.append(card(name, title, sub))
        nav.append(f'<a href="#{sid}"><b>{move}.</b>{label}</a>')
        tipped = " tipped" if sid in TIPPED else ""
        sections.append(f'<section class="question" id="{sid}" aria-labelledby="h-{sid}"><div class="wrap">\n'
                        f'<div class="q-head"><span class="badge{tipped}" aria-hidden="true"><span class="glyph">{glyph}</span></span>'
                        f'<h2 id="h-{sid}"><span class="move">move {move}</span>{short}. {html.escape(question)}</h2></div>\n'
                        f'<p class="q-note">{html.escape(note)}</p>\n' + "\n".join(cards) + "\n</div></section>")

    games, period, countries = facts(figs)
    fig_json = json.dumps(figs, separators=(",", ":"))
    for bad in FORBIDDEN:
        if bad in fig_json:
            raise ValueError(f"figure data contains {bad!r}, which must not be published")

    page = (ROOT / "template.html").read_text()
    values = {
        "NAV": "\n  ".join(nav), "SECTIONS": "\n\n".join(sections), "FIGS": fig_json.replace("</", "<\\/"),
        "GAMES": f"{games:,}", "PERIOD": period, "COUNTRIES": str(countries),
        "H_NUMBER": html.escape(headline["number"]), "H_SENTENCE": html.escape(headline["sentence"]),
        "H_CAVEAT": html.escape(headline["caveat"]), "H_N": html.escape(headline["n"]),
        **clock(headline), "FROZEN": FROZEN, "BUILT": f"{date.today():%-d %B %Y}",
    }
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)
    left = re.findall(r"\{\{[A-Z_]+\}\}", page)
    if left:
        raise ValueError(f"unfilled placeholders: {left}")

    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(page)
    js = ROOT / "vendor" / PLOTLY_JS
    if not js.exists():
        raise FileNotFoundError(f"{js} missing: copy plotly.min.js from the plotly 5.24.1 package (see README)")
    shutil.copy(js, SITE / PLOTLY_JS)
    shutil.copy(ROOT / "style.css", SITE / "style.css")
    shutil.copytree(ROOT / "vendor" / "fonts", SITE / "fonts", dirs_exist_ok=True)
    print(f"site/index.html: {len(page) / 1e6:.1f} MB, {len(figs)} charts, {games:,} games, {period}, {countries} countries")


if __name__ == "__main__":
    main()
