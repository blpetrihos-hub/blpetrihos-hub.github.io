"""Build the PDF brief on chip policy in Congress.

    python data/make_data.py     # if the bills have moved: writes data/data.json
    python chip_brief.py         # writes content/Chip_Policy_in_Congress_December_2026.pdf
    python build.py              # copies the PDF into the site and checks that it is current

The brief covers the eight chip measures of the guide's chapter on Congress and nothing else: what
each would do, where it stands and the dates ahead. Its words are in content/chip_brief.html and its
layout in site/chip_brief.css. Everything that can change when a bill moves is filled in from the
chip_bills block of the data file: where each measure stands, the two tables and the calendar figure.
The script stops if a sentence no longer matches the data.

The page is laid out as HTML and printed to PDF by Chrome or Chromium, which has to be installed.
Set the CHROME environment variable if it is not on the path. With PyMuPDF installed the script also
writes the document's title, author and bookmarks into the PDF; without it the PDF is the same, less
those.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

import build
from build import BILLS, CB, ROOT, SOURCES, bill_status, day, esc, long_date, shown_url

TITLE = "Chip Policy in Congress, December 2026"
GUIDE_URL = build.META["page_url"]
W = 660                                                  # width of the drawings, in their own units


def source(key):
    if key not in SOURCES:
        raise SystemExit(f"cited but not in sources.json: {key}")
    return SOURCES[key]


def short_date(iso):
    return f"{build.MONTHS[int(iso[5:7]) - 1][:3]} {int(iso[8:])}"


def reach(m):
    return len(m["steps"])


# ---------------------------------------------------------------------------------------------------
# Figure 1: the month's calendar, to scale by day
# ---------------------------------------------------------------------------------------------------
def fig_calendar():
    cal, as_of = CB["calendar"], CB["as_of"]
    num = lambda iso: date.fromisoformat(iso).toordinal()
    d0, d1, now = num(cal["start"]), num(cal["end"]), num(as_of)
    left = right = 16
    radius, step = 8.6, 22
    gap = 2 * radius + 3
    x = lambda d: left + (W - left - right) * (d - d0) / (d1 - d0)
    # Dates that fall on neighboring days are set on different levels, above and below the line.
    lanes, last, placed = [-1, 1, -2, 2, -3, 3], {}, []
    for when, what, _ in cal["events"]:
        px = x(num(when))
        lane = next((k for k in lanes if k not in last or px - last[k] >= gap), lanes[-1])
        last[lane] = px
        placed.append((px, lane, when > as_of))
    up = max([-lane for _, lane, _ in placed if lane < 0], default=0)
    down = max([lane for _, lane, _ in placed if lane > 0], default=0)
    axis = 22 + up * step + radius
    height = axis + down * step + radius + 26
    out = [f'<svg class="viz" viewBox="0 0 {W} {height:.0f}" role="img" aria-label="Calendar strip from {long_date(cal["start"])} '
           f'to {long_date(cal["end"])} with {len(placed)} numbered dates. The list below gives each one.">']
    nx = (x(now) + x(now + 1)) / 2
    out.append(f'<rect class="v-ahead" x="{nx:.1f}" y="17" width="{W - nx:.1f}" height="{height - 17 - 22:.1f}"/>')
    out.append(f'<line class="v-mark" x1="{nx:.1f}" x2="{nx:.1f}" y1="17" y2="{height - 22:.1f}"/>')
    out.append(f'<text class="v-mark-label" x="{nx:.1f}" y="11" text-anchor="middle">Read {short_date(as_of)}</text>')
    out.append(f'<line class="v-axis" x1="{left}" x2="{W - right}" y1="{axis:.1f}" y2="{axis:.1f}"/>')
    for d in range(d0, d1 + 1):
        week, end = (d - d0) % 7 == 0, d == d1
        tick = 4 if week or end else 2
        out.append(f'<line class="v-axis" x1="{x(d):.1f}" x2="{x(d):.1f}" y1="{axis - tick:.1f}" y2="{axis + tick:.1f}"/>')
        # The last weekly label would run into the closing date, which matters more.
        if end or (week and x(d1) - x(d) > 46):
            anchor, tx = ("start", 2) if d == d0 else ("end", W - 2) if end else ("middle", x(d))
            out.append(f'<text x="{tx:.1f}" y="{height - 6:.1f}" text-anchor="{anchor}">{short_date(date.fromordinal(d).isoformat())}</text>')
    for k, (px, lane, ahead) in enumerate(placed, 1):
        cy = axis + lane * step
        out.append(f'<g class="v-date {"ahead" if ahead else "past"}">'
                   f'<line x1="{px:.1f}" x2="{px:.1f}" y1="{axis:.1f}" y2="{cy + (radius if lane < 0 else -radius):.1f}"/>'
                   f'<circle class="v-pin" cx="{px:.1f}" cy="{axis:.1f}" r="2.2"/>'
                   f'<circle class="v-disc" cx="{px:.1f}" cy="{cy:.1f}" r="{radius}"/>'
                   f'<text x="{px:.1f}" y="{cy + 3.2:.1f}" text-anchor="middle">{k}</text></g>')
    out.append("</svg>")
    events = cal["events"]
    notes = "".join(f'<li{" class=ahead" if when > as_of else ""}><b>{day(when)}.</b> {esc(what)}</li>' for when, what, _ in events)
    legend = (f'<ul class="legend"><li>{long_date(cal["start"])} to {long_date(cal["end"])}</li>'
              f'<li><i class="dot past"></i>Happened by {long_date(as_of)}</li>'
              '<li><i class="dot ahead"></i>Still ahead on that date</li></ul>')
    return legend + "".join(out) + f'<ol class="dates">{notes}</ol>'


# ---------------------------------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------------------------------
def table(number, caption, head, rows, widths, first_bold=True, nowrap=(), keep=True):
    cols = "".join(f'<col style="width: {w}%">' for w in widths)
    th = "".join(f"<th>{h}</th>" for h in head)
    body = []
    for r in rows:
        if isinstance(r, str):
            body.append(f'<tr class="group"><td colspan="{len(head)}">{r}</td></tr>')
            continue
        cells = []
        for i, c in enumerate(r):
            cls = " ".join(k for k in ("first" if i == 0 and first_bold else "", "nowrap" if i in nowrap else "") if k)
            cells.append(f'<td class="{cls}">{c}</td>' if cls else f"<td>{c}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<div class="tbl{" keep" if keep else ""}" id="table-{number}"><table><caption><b>Table {number}.</b> {caption}</caption><colgroup>{cols}</colgroup>'
            f'<thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def table_status(m):
    """Where a measure in committee stands, in one line."""
    if m["outcome"] or reach(m) > 1:
        return bill_status(m)
    return f'<b>In committee</b> since {long_date(m["steps"][0])}: {m["where"].removesuffix(" Committee")}.'


def tables():
    s6, usd = CB["s6088"], lambda v: f"${v:,}"
    s48, h11, cr = CB["s4810"], CB["hr11466"], CB["credit_48d"]
    days = lambda key: f'{s6[key]} days'
    t = {}

    if s6["chip_security_rule_years"] != 1:
        raise SystemExit("Table 1 says the chip security rule is due in one year; the data no longer does")
    t["law"] = table(
        1, "What S. 6088 requires on chips, summarized from the enrolled text. Deadlines count from the day the Act becomes law. "
           "Its sections on attempts to copy US artificial intelligence models and on a fentanyl sanctions law are left out.",
        ["Part", "What the Act requires"],
        [
            ["Licenses for advanced AI chips",
             "Exporting a covered chip to a buyer located or headquartered in a country of concern, or whose parent company is, "
             "requires a license, and a general license cannot meet the requirement. For restricted chips Commerce must deny "
             "every license to a buyer located in a country of concern, or to a company on the US list of Chinese military "
             "companies wherever it is located. A "
             f'restricted chip has a total processing performance of {s6["restricted_total_processing_performance"]:,} or more or '
             f'a total DRAM bandwidth of {s6["restricted_dram_bandwidth_gb_per_second"]:,} gigabytes per second or more.'],
            ["Notice to Congress",
             f'At least {s6["notice_to_congress_days"]} days before it approves a license for a covered chip, Commerce must send '
             "Congress the application. The file has to certify that US customers will not wait longer as a result, and that "
             f'shipments of the chip to China and Macau will be no more than {s6["china_share_of_us_shipments_cap_pct"]} '
             "percent of those shipped to customers in the United States."],
            ["Remote access",
             f'Within {days("remote_access_rule_days")}, Commerce must publish final rules requiring a license for a person tied '
             "to a country of concern to gain access to covered chips, above a level of computing power that Commerce sets."],
            ["Allies and chipmaking equipment",
             f'Within {days("equipment_list_days")}, Commerce must send Congress a list of the “key chokepoint” equipment for '
             "making advanced chips. Commerce and the State Department then seek agreements with the allied countries that "
             f'supply it, and within {days("equipment_rule_days")} must certify, country by country, whether the ally’s controls '
             "match. Where they do not, US rules are to extend to that equipment."],
            ["Checks against diversion",
             "Within one year, Commerce must require covered chip products that are exported to be secured by a “chip security "
             "mechanism,” a way of verifying that a chip has not been illegally diverted."],
            ["Strategy",
             f'Within {days("strategy_days")}, Commerce must send Congress a strategy, which the Act calls the American '
             "Artificial Intelligence Victory Strategy."],
            ["Enforcement and licensing",
             f'The maximum civil penalty rises from {usd(s6["civil_penalty_from_usd"])} to {usd(s6["civil_penalty_to_usd"])}, or from '
             f'{s6["civil_penalty_multiple_from"]} to {s6["civil_penalty_multiple_to"]} the value of the transaction. Cases can be '
             f'brought for {s6["limitation_years"]} years after a violation. Commerce is to station at least '
             f'{s6["export_control_officers"]} export control officers at US posts abroad, and is given a target of '
             f'{s6["license_decision_target_days"]} days to decide a license application.'],
        ], (21, 79), keep=False)

    # What each measure in committee would do, in more words than the data file's one line.
    would = {
        "s5809": "Extends the tax credit for building chip plants, section 48D of the tax code. The credit, raised in 2025 "
                 f'from {cr["earlier_rate_pct"]} to {cr["rate_pct"]} percent of the investment, does not apply to property whose '
                 f'construction begins after {long_date(cr["closes_to_construction_beginning_after"])}. The bill would change that '
                 f'one date to {long_date(cr["s5809_would_move_that_to"])}. A project begun in time still qualifies, so '
                 f'what closes on {day(cr["closes_to_construction_beginning_after"])} is the door to new projects.{{{{cite:usc-48d}}}}',
        "s4810": "Would have the National Semiconductor Technology Center make competitive grants of up to "
                 f'${s48["grant_cap_usd"] // 1000000} million each, for up to five years, to partnerships of a two-year college or '
                 "vocational school, an employer in the industry and a state or local government. The federal share is capped at "
                 f'{s48["federal_share_cap_pct"]} percent. Requires a five-year national strategy for the chip workforce. '
                 "Provides no new money: the grants would come from the workforce fund the CHIPS Act already created.",
        "s5835": "Directs SelectUSA, the Commerce Department’s program for attracting foreign investment, to ask state economic "
                 "development agencies how to bring more foreign direct investment into US chip manufacturing, and to report to "
                 "Congress within two years. Authorizes no additional money.",
        "s5933": "Directs the Secretary of State to seek arrangements with priority countries to prevent, detect and investigate "
                 "the diversion of advanced chips, through shared information, site visits and training for their enforcement agencies.",
        "s5950": "Would prohibit the export of artificial intelligence technology, which the bill defines to include "
                 "semiconductors, to China from 180 days after enactment. Would also bar US persons from advancing artificial "
                 "intelligence capabilities there. It goes further than S. 6088, which orders refusal only for the most capable chips.",
        "hr11466": f'Would tax sales of certain AI chips by their makers and importers, at {h11["tax_rate_2027_pct"]} percent in 2027, '
                   f'and use the money for a credit of up to ${h11["credit_cap_per_device_usd"]} per device for buyers of consumer '
                   "electronics when memory prices run above a benchmark.",
    }
    waiting = [m for m in CB["measures"] if reach(m) == 1]
    if {m["id"] for m in waiting} != set(would):
        raise SystemExit("Table 2 describes the measures in committee; the data now has a different set there")
    rows = []
    for g, label in (("build", "Would build capacity at home"), ("restrict", "Would restrict further"), ("other", "Consumer prices")):
        rows.append(label)
        for m in waiting:
            if m["group"] == g:
                rows.append([
                    f'<a href="{esc(source(m["id"])["url"])}">{m["number"]}</a>{{{{cite:{m["id"]}}}}}'
                    f'<span class="sub">{m["name"]}</span><span class="sub">{m["sponsor"].replace(", with ", ",<br>with ")}</span>',
                    f'{would[m["id"]]}<span class="stands">{table_status(m)}</span>'])
    t["waiting"] = table(
        2, f'The six measures in committee on {long_date(CB["as_of"])}. What each would do is summarized from its text. '
           "Each bill number opens its page on Congress.gov.",
        ["Measure", "What it would do, and where it stands"], rows, (29, 71), keep=False)
    return t


# ---------------------------------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------------------------------
def assemble():
    body = (ROOT / "content" / "chip_brief.html").read_text(encoding="utf-8")
    t = tables()
    figs = {"calendar": fig_calendar}
    body = re.sub(r"\{\{fig:([a-z]+)\}\}", lambda m: figs[m.group(1)](), body)
    body = re.sub(r"\{\{table:([a-z]+)\}\}", lambda m: t[m.group(1)], body)
    body = re.sub(r"\{\{status:([a-z0-9]+)\}\}", lambda m: bill_status(BILLS[m.group(1)]), body)
    body = body.replace("{{asof}}", long_date(CB["as_of"]))
    body = body.replace("{{guide}}", f'<a href="{GUIDE_URL}">{shown_url(GUIDE_URL)}</a>')

    def img(m):
        path = ROOT / "site" / "img" / m.group(1)
        if not path.exists():
            raise SystemExit(f"illustration missing: {path.name}")
        return path.as_uri()
    body = re.sub(r"\{\{img:([a-z0-9.-]+)\}\}", img, body)

    # Sources, numbered in the order they are first cited
    order = []

    def cite(m):
        for key in (k.strip() for k in m.group(1).split(",")):
            source(key)
            if key not in order:
                order.append(key)
        numbers = sorted(order.index(k.strip()) + 1 for k in m.group(1).split(","))
        return '<sup class="cite">' + "".join(f'<a href="#src-{n}">{n}</a>' for n in numbers) + "</sup>"
    body = re.sub(r"\{\{cite:([a-z0-9,\- ]+)\}\}", cite, body)

    notes = ['<section class="sources">', '<h2 data-id="sources" unnumbered>Sources</h2>', "<ol>"]
    for i, key in enumerate(order, 1):
        s = source(key)
        # The brief says once, under About this brief, that each bill was read on Congress.gov.
        text = re.sub(r" The (enrolled text|text as introduced) and the record of actions on Congress\.gov\.$", "", s["text"])
        notes.append(f'<li id="src-{i}">{text} <a class="where" href="{esc(s["url"])}">{shown_url(s["url"])}</a></li>')
    notes.append("</ol>")
    notes.append("</section>")
    body = body.replace("{{sources}}", "\n".join(notes))

    # Section numbers
    sec, seen = 0, set()

    def heading(m):
        nonlocal sec
        sid, unnumbered, text = m.group(1), m.group(2), m.group(3)
        if sid in seen:
            raise SystemExit(f"two headings share the id {sid}")
        seen.add(sid)
        if unnumbered:
            return f'<h2 id="{sid}">{text}</h2>'
        sec += 1
        return f'<h2 id="{sid}"><span class="n">{sec}</span> {text}</h2>'
    body = re.sub(r'<h2 data-id="([a-z-]+)"( unnumbered)?>(.*?)</h2>', heading, body)

    left = re.findall(r"\{\{[^}]+\}\}", body)
    if left:
        raise SystemExit(f"unfilled markers: {left}")
    for kind, ids, caps in (
        ("figure", re.findall(r'<figure id="fig-(\d+)"', body), re.findall(r"<figcaption>Figure (\d+)\.", body)),
        ("table", re.findall(r'id="table-(\d+)"', body), re.findall(r"<caption><b>Table (\d+)\.", body)),
    ):
        if ids != [str(i) for i in range(1, len(ids) + 1)] or caps != ids:
            raise SystemExit(f"{kind} numbers out of order: ids {ids}, captions {caps}")
    return body, order


def checks(body):
    """Sentences in the brief that depend on the data. The script stops where one no longer holds."""
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))
    ms = CB["measures"]
    s6, h6, cr = CB["s6088"], CB["hr6207"], CB["credit_48d"]
    sent = [m for m in ms if reach(m) >= 4]
    waiting = [m for m in ms if reach(m) == 1]
    count = lambda group: sum(1 for m in waiting if m["group"] == group)
    sorted_as_written = len(waiting) == 6 and (count("build"), count("restrict"), count("other")) == (3, 2, 1)
    began = BILLS["hr6207"]["steps"][0]
    # The sentences the brief shares with the guide's chapter are checked by the guide's own list.
    shared = dict(build.bill_facts())
    same = ["bills: Figure 10 title", "S. 6088 in the Senate", "S. 6088 in the House",
            "S. 6088 thresholds", "S. 6088 notice", "S. 6088 China share", "S. 6088 penalty", "S. 6088 enforcement",
            "S. 6088 tenth day", "H.R. 6207 tenth day", "H.R. 6207 path", "H.R. 6207 term",
            "credit rate", "credit end", "credit extension", "S. 4810 grants", "S. 4810 share", "H.R. 11466",
            "end of the Congress"]
    missing = [name for name in same if name not in shared]
    if missing:
        raise SystemExit(f"the guide no longer checks: {missing}")
    facts = [(name, shared[name]) for name in same]
    # Figure 1 numbers its dates in order, so the deadlines are the last ones only while they come last.
    kinds = [kind for _, _, kind in CB["calendar"]["events"]]
    ahead = kinds.count("deadline")
    last = ahead and kinds[-ahead:] == ["deadline"] * ahead
    facts += [
        ("two reached the President", "Two of the eight measures reached the President." if len(ms) == 8 and len(sent) == 2 else None),
        ("no signature on either", f'On {long_date(CB["as_of"])} Congress.gov recorded no signature on either.'
            if len(sent) == 2 and not any(m["outcome"] for m in ms) else None),
        ("six in committee", "Six stayed in committee. Three would support chip manufacturing at home," if sorted_as_written else None),
        ("the other three", "two would restrict exports further, and one would tax sales of AI chips" if sorted_as_written else None),
        ("the four deadlines", f'{day(cr["closes_to_construction_beginning_after"])} for the plant tax credit, {day(s6["tenth_day"])} and '
                               f'{day(h6["tenth_day"])} for the President’s ten days on the two bills, and {day(CB["congress_ends"])}, when'),
        ("what is in committee", "Six measures were still in the committee they were first referred to, and the record shows no "
                                 "action on any of them since it was introduced."
            if sorted_as_written else None),
        ("the dates in Figure 1", f"They are the dates numbered {len(kinds) - ahead + 1} to {len(kinds)} in Figure 1." if last else None),
        ("the President's statement", f'On {day(s6["president_statement"])} the President told NBC News'),
        ("H.R. 6207 introduced", f"was introduced in {build.MONTHS[int(began[5:7]) - 1]} {began[:4]}"),
        ("what closes", f'what closes on {day(cr["closes_to_construction_beginning_after"])} is the door to new projects.'),
    ]
    bad = [(name, s) for name, s in facts if s is None or s not in text]
    for name, s in bad:
        print("  the brief does not say:", name, "->", s)
    if bad:
        raise SystemExit(f"{len(bad)} sentence(s) in the brief do not match the data")
    return len(facts)


PAGE_CSS = """
@page {{
  size: Letter; margin: 0.62in 0.8in 0.74in;
  @bottom-left {{ content: "{title}"; font: 600 7.4pt Inter, "Segoe UI", Arial, sans-serif; color: #5b6573; }}
  @bottom-center {{ content: "Information as of {as_of}"; font: 7.4pt Inter, "Segoe UI", Arial, sans-serif; color: #5b6573; }}
  @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font: 7.4pt Inter, "Segoe UI", Arial, sans-serif; color: #5b6573; }}
}}
"""


def typeset(text):
    """Keep a bill number, a date, a vote or a number and its unit on one line. Tags are left alone."""
    months = "|".join(build.MONTHS) + "|" + "|".join(sorted({m[:3] for m in build.MONTHS}))
    nb = "\u00a0"

    def fix(t):
        t = re.sub(r"\b(S\.|H\.R\.) (?=\d)", rf"\1{nb}", t)
        t = re.sub(rf"\b({months}) (?=\d{{1,2}}\b)", rf"\1{nb}", t)
        t = re.sub(r"(\d) (percent|million|billion|days|years|gigabytes|pages)\b", rf"\1{nb}\2", t)
        t = re.sub(r"\b(Table|Figure|[Ss]ection|Group) (?=[\dD])", rf"\1{nb}", t)
        t = re.sub(r"(\d{3}) to (?=\d\b)", rf"\1{nb}to{nb}", t)            # a vote, as in 331 to 0
        return t
    parts = re.split(r"(<[^>]+>)", text)
    return "".join(part if i % 2 else fix(part) for i, part in enumerate(parts))


def page(body):
    css = (ROOT / "site" / "chip_brief.css").read_text(encoding="utf-8")
    css += PAGE_CSS.format(title=TITLE, as_of=long_date(CB["as_of"]))
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>{TITLE}</title>\n'
            f'<meta name="author" content="Ben Petrihos">\n<style>\n{css}</style>\n</head>\n<body>\n{typeset(body)}\n</body>\n</html>\n')


def chrome():
    names = [os.environ.get("CHROME"), "google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "chrome",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for name in names:
        if name and (shutil.which(name) or Path(name).exists()):
            return shutil.which(name) or name
    raise SystemExit("Chrome or Chromium is needed to print the brief to PDF. Install one, or set CHROME to its path.")


def headings(body):
    """Every section and subsection heading in order: its level and its title in plain words."""
    found = []
    for level, inner in re.findall(r"<h([23])[^>]*>(.*?)</h\1>", body, flags=re.S):
        found.append((int(level), re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", inner))).strip()))
    return found


def render(page_html, pdf, heads):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "chip_brief.html"
        src.write_text(page_html, encoding="utf-8")
        out = Path(tmp) / "chip_brief.pdf"
        cmd = [chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
               "--generate-pdf-document-outline", f"--user-data-dir={Path(tmp) / 'profile'}", f"--print-to-pdf={out}", src.as_uri()]
        # Some installs wrap Chrome so that it stays open after printing. Wait for the file, not the exit.
        job, size = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), -1
        for _ in range(240):
            time.sleep(0.5)
            now = out.stat().st_size if out.exists() else -1
            if job.poll() is not None or (now > 0 and now == size):
                break
            size = now
        if job.poll() is None:
            job.terminate()
            job.wait(timeout=20)
        if not out.exists() or out.stat().st_size < 10000:
            raise SystemExit("Chrome did not write the PDF")
        pages = None
        try:
            import pymupdf
        except ImportError:
            shutil.copy(out, pdf)
        else:
            doc = pymupdf.open(out)
            pages = doc.page_count
            # Chrome makes a bookmark of every heading. Give each its plain title: the printed heading
            # may be set in capitals or carry its number with no space after it.
            marks = doc.get_toc()
            if [m[0] for m in marks] == [1] + [level for level, _ in heads]:
                marks[0][1] = TITLE
                for (_, title), m in zip(heads, marks[1:]):
                    m[1] = title
                doc.set_toc(marks)
            doc.set_metadata(dict(
                title=f"{TITLE}: A Brief on Eight Measures before the {CB['congress']}th Congress",
                author="Ben Petrihos", subject=f"Information as of {long_date(CB['as_of'])}. Prepared for the Statecraft Simulations Group.",
                keywords="semiconductors, export controls, CHIPS Act, Congress, policy brief",
                creator="Techno Economic Diffusion research guide", producer=doc.metadata.get("producer") or ""))
            doc.save(pdf, garbage=3, deflate=True)
            doc.close()
        if pages is None:
            pages = len(re.findall(rb"/Type\s*/Page\b", pdf.read_bytes()))
        return pages


def main():
    body, order = assemble()
    checked = checks(body)
    pdf = ROOT / "content" / build.CHIP_BRIEF_PDF
    if "--html" in sys.argv:                          # the page as Chrome prints it, to open in a browser
        preview = ROOT / "chip_brief_preview.html"
        preview.write_text(page(body), encoding="utf-8")
        print(f"wrote {preview.name}")
        return
    pages = render(page(body), pdf, headings(body))
    stamp = dict(pdf=build.CHIP_BRIEF_PDF, as_of=CB["as_of"], pages=pages, cites=order)
    stamp["fingerprint"] = build.chip_brief_fingerprint(order)
    (ROOT / "content" / "chip_brief.json").write_text(json.dumps(stamp, indent=1) + "\n", encoding="utf-8")
    print(f"wrote content/{build.CHIP_BRIEF_PDF}  ({pages} pages, {pdf.stat().st_size / 1024:.0f} KB, {len(order)} sources, "
          f"{checked} sentences checked against the data)")


if __name__ == "__main__":
    main()
