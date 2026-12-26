"""Build the PDF report on chip policy in Congress.

    python data/make_data.py     # if the bills have moved: writes data/data.json
    python report.py             # writes content/Chip_Policy_in_Congress_December_2026.pdf
    python build.py              # copies the PDF into the site and checks that it is current

The report is a standalone version of the guide's chapter on Congress. Its words are in
content/report.html and its layout in site/report.css. Everything that can change when a bill moves
is filled in from the chip_bills block of the data file: where each measure stands, the counts, the
tables and the three figures. The script stops if a sentence no longer matches the data.

The page is laid out as HTML and printed to PDF by Chrome or Chromium, which has to be installed.
Set the CHROME environment variable if it is not on the path. With PyMuPDF installed the script prints
twice: the first pass tells it which page each section starts on, and the second puts those page
numbers in the contents on the first page. It also writes the document's title, author and bookmarks.
Without PyMuPDF the PDF is the same, less the page numbers in the contents and those details.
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
from build import BILLS, CB, D, ROOT, SOURCES, TIERS, bill_status, day, esc, long_date, shown_url

TITLE = "Chip Policy in Congress, December 2026"
GUIDE_URL = build.META["page_url"]
W = 660                                                  # width of the drawings, in their own units
GROUPS = {"restrict": "Restricts", "build": "Builds", "other": "Taxes and credits"}
CHAIN = {"invention": ("inv", "Invention"), "diffusion": ("dif", "Diffusion"), None: ("", "Outside the chain")}

# Sources the report cites that the guide does not, and entries whose wording speaks of "this guide".
REPORT_TIERS = dict(TIERS, guide="Research guide")
REPORT_SOURCES = {
    "guide": {
        "tier": "guide", "url": GUIDE_URL + "#congress",
        "text": f'<em>{build.META["title"]}: {build.META["shorttitle"]}</em>. Its chapter on chip policy in Congress '
                "covers the same measures, and its data file holds the numbers behind the figures here.",
    },
    "brief": dict(SOURCES["brief"], text="“Techno Economic Diffusion: A Short Brief on the Ideas of Paul Kennedy and "
                                         "Jeffrey Ding,” four pages. The brief the research guide is built around."),
}
VIA = {"tpna": "Cited as reported in <em>Technology Policy as Statecraft</em>; not opened again for this report."}


def source(key):
    if key in REPORT_SOURCES:
        return REPORT_SOURCES[key]
    if key not in SOURCES:
        raise SystemExit(f"cited but not in sources.json: {key}")
    return SOURCES[key]


def short_date(iso):
    return f"{build.MONTHS[int(iso[5:7]) - 1][:3]} {int(iso[8:])}"


def reach(m):
    return len(m["steps"])


# ---------------------------------------------------------------------------------------------------
# The counts under the summary
# ---------------------------------------------------------------------------------------------------
def tiles():
    ms = CB["measures"]
    law = [m for m in ms if m["outcome"] and m["outcome"]["kind"] in ("signed", "unsigned")]
    with_president = [m for m in ms if reach(m) == 4 and not m["outcome"]]
    committee = [m for m in ms if reach(m) == 1]
    cells = [
        ("", len(ms), "measures followed"),
        ("", len(with_president), "with the President, unsigned"),
        ("warm", len(committee), "still in committee"),
        ("", len(law), f'had become law by {day(CB["as_of"])}'),
    ]
    items = "".join(f'<li class="{cls}"><b>{n}</b><span>{label}</span></li>' for cls, n, label in cells)
    return f'<ul class="tiles" aria-label="The eight measures in four counts">{items}</ul>'


# ---------------------------------------------------------------------------------------------------
# Figure 1: how far each measure moved
# ---------------------------------------------------------------------------------------------------
def fig_stages():
    stages, ms = CB["stages"], CB["measures"]
    left, right, top, row = 46, 46, 30, 36
    x = lambda i: left + (W - left - right) * i / (len(stages) - 1)
    height = top + row * len(ms) + 2
    out = [f'<svg class="viz" viewBox="0 0 {W} {height}" role="img" aria-label="Chart of how far each of {len(ms)} chip measures '
           f'had moved through Congress by {long_date(CB["as_of"])}. Table 1 gives the same information.">']
    for i, name in enumerate(stages):
        out.append(f'<line class="v-grid" x1="{x(i):.1f}" x2="{x(i):.1f}" y1="20" y2="{height - 2}"/>')
        out.append(f'<text class="v-step" x="{x(i):.1f}" y="12" text-anchor="middle">{esc(name)}</text>')
    out.append(f'<line class="v-axis" x1="0" x2="{W}" y1="20" y2="20"/>')
    for r, m in enumerate(ms):
        y0, n, g = top + r * row, reach(m), m["group"]
        rail = y0 + 20
        plate = len(m["number"]) * 6.2 + len(m["short"]) * 5.2 + 22
        out.append(f'<rect class="v-plate" x="{W / 2 - plate / 2:.1f}" y="{y0 - 1}" width="{plate:.1f}" height="14"/>')
        out.append(f'<text class="v-label" x="{W / 2}" y="{y0 + 10}" text-anchor="middle">'
                   f'<tspan>{esc(m["number"])}</tspan>  {esc(m["short"])}</text>')
        out.append(f'<line class="v-rail" x1="{x(0):.1f}" x2="{x(len(stages) - 1):.1f}" y1="{rail}" y2="{rail}"/>')
        if n > 1:
            out.append(f'<line class="v-done {g}" x1="{x(0):.1f}" x2="{x(n - 1):.1f}" y1="{rail}" y2="{rail}"/>')
        for i in range(len(stages)):
            if i < n:
                out.append(f'<circle class="v-dot {g}" cx="{x(i):.1f}" cy="{rail}" r="{6.2 if i == n - 1 else 3.8}"/>')
            else:
                out.append(f'<circle class="v-open" cx="{x(i):.1f}" cy="{rail}" r="3.6"/>')
        out.append(f'<text class="v-when" x="{x(n - 1):.1f}" y="{rail + 15.5}" text-anchor="middle">{short_date(m["steps"][-1])}</text>')
    out.append("</svg>")
    legend = "".join(f'<li><i class="{g}"></i>{esc(CB["groups"][g])}</li>' for g in ("restrict", "build", "other"))
    return f'<ul class="legend">{legend}</ul>' + "".join(out)


# ---------------------------------------------------------------------------------------------------
# Figure 2: the measures on the chain
# ---------------------------------------------------------------------------------------------------
def chain_items(column):
    items = []
    for m in CB["measures"]:
        if m["chain"] != column:
            continue
        cls = " ".join(c for c in ("build" if m["group"] == "build" else "", "reached" if reach(m) >= 4 else "") if c)
        items.append(f'<li class="{cls}"><b>{m["number"]} <em>{bill_status(m, short=True)}</em></b><span>{m["gloss"]}</span></li>')
    if not items:
        raise SystemExit(f"no chip measure acts on {column}")
    return "".join(items)


def fig_chain():
    where = lambda k: bill_status(BILLS[k], short=True)
    off = BILLS["hr11466"]
    return f"""<figure id="fig-2" class="fig">
<p class="fig-title">The two measures that moved restrict. The three that would add plants, skills or investment did not move</p>
<p class="fig-sub">The eight measures placed on the chain from invention to power, by the step each acts on, with where each stood on {long_date(CB["as_of"])}</p>
<ul class="legend"><li><i class="restrict"></i>Restricts</li><li><i class="build"></i>Builds</li><li><i class="pill"></i>Sent to the President</li></ul>
<div class="chain">
<div class="chain-col inv"><header><span class="step-n">Step 1</span><p class="step-name">Invention</p><p class="step-what">Who may buy or use the most advanced chips.</p></header><ul>{chain_items("invention")}</ul></div>
<div class="chain-col dif"><header><span class="step-n">Step 2</span><p class="step-name">Diffusion</p><p class="step-what">Plants, trained people and investment at home.</p></header><ul>{chain_items("diffusion")}</ul></div>
<div class="chain-col pow"><header><span class="step-n">Step 3</span><p class="step-name">Power</p><p class="step-what">Decades. The result of the first two steps.</p></header><ul><li class="none"><b>No measure acts here</b><span>Power arrives late, from the first two steps. A bill can reach it only through them.</span></li></ul></div>
<div class="chain-off"><p class="kicker">Left off the chain</p><p><b>{off["number"]}</b> taxes sales of AI chips to pay for a credit on consumer devices. It acts on prices. {where("hr11466")}.</p></div>
</div>
<div class="chain-band"><p class="band-title">Weak points in the chain that the month touched</p><ul>
<li><b>Skills shortfall</b>One measure of the eight, S. 4810, is about training. {where("s4810")}.</li>
<li><b>Stop-start policy</b>The plant tax credit closes to new construction after {long_date(CB["credit_48d"]["closes_to_construction_beginning_after"])}. S. 5809 would extend it. {where("s5809")}.</li>
<li><b>Diffusion deficit</b>All eight act on who makes, buys or pays for chips. None is about other industries putting them to use.</li>
</ul></div>
<figcaption>Figure 2. The eight chip measures placed on the chain from invention through diffusion to power, with where each stood on {long_date(CB["as_of"])}. H.R. 6207 sits under diffusion because it governs the plants that CHIPS Act funds are building, though what it does there is restrict. The placement is this report’s judgment. Source: the text and the record of actions for each bill on Congress.gov.</figcaption>
</figure>"""


# ---------------------------------------------------------------------------------------------------
# Figure 3: the month's calendar, to scale by day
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
    legend = (f'<ul class="legend"><li><i class="dot past"></i>Happened by {long_date(as_of)}</li>'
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
        cells = []
        for i, c in enumerate(r):
            cls = " ".join(k for k in ("first" if i == 0 and first_bold else "", "nowrap" if i in nowrap else "") if k)
            cells.append(f'<td class="{cls}">{c}</td>' if cls else f"<td>{c}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<div class="tbl{" keep" if keep else ""}" id="table-{number}"><table><caption><b>Table {number}.</b> {caption}</caption><colgroup>{cols}</colgroup>'
            f'<thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def table_status(m):
    """Where a measure stands, in the short form Table 1 has room for."""
    n = reach(m)
    if m["outcome"] or n in (2, 3):
        return bill_status(m)
    if n == 4:
        return (f'<b>With the President</b> since {long_date(m["steps"][3])}. '
                f'No signature on record as of {long_date(CB["as_of"])}.')
    return f'<b>In committee</b> since {long_date(m["steps"][0])}: {m["where"].removesuffix(" Committee")}.'


def tables():
    s6, usd = CB["s6088"], lambda v: f"${v:,}"
    t = {}
    rows = []
    for b in CB["measures"]:
        cls, label = CHAIN[b["chain"]]
        rows.append([
            f'<a href="{esc(source(b["id"])["url"])}">{b["number"]}</a>{{{{cite:{b["id"]}}}}}<span class="sub">{b["name"]}</span><span class="sub">{b["sponsor"]}</span>',
            b["does"], table_status(b),
            f'<i class="key {b["group"]}"></i>{GROUPS[b["group"]]}<br><span class="tag {cls}">{label}</span>',
        ])
    t["bills"] = table(
        1, f'Chip measures before the {CB["congress"]}th Congress in December 2026, as of {long_date(CB["as_of"])}. '
           "What each would do is summarized from its text. The last column is this report’s reading. Each bill number opens its page on Congress.gov.",
        ["Measure", "What it would do", "Where it stands", "What it acts on"], rows, (22, 43, 21, 14), keep=False)

    t["parts"] = table(
        2, "The five parts of S. 6088 that bear on chips, summarized from the enrolled text.",
        ["Part", "What the Act requires"],
        [
            ["Licenses for advanced AI chips",
             "Exporting a covered chip to a buyer located or headquartered in a country of concern, or whose parent company is "
             "headquartered in one, requires a license, and a general license cannot be used to meet the requirement. For "
             "restricted chips the Act orders refusal. Commerce must deny every license to send one to a buyer located in a "
             "country of concern, or to a company on the US list of Chinese military companies wherever it is located. A "
             f'restricted chip has a total processing performance of {s6["restricted_total_processing_performance"]:,} or more or '
             f'a total DRAM bandwidth of {s6["restricted_dram_bandwidth_gb_per_second"]:,} gigabytes per second or more.'],
            ["Notice to Congress",
             f'At least {s6["notice_to_congress_days"]} days before it approves a license for a covered chip, the Commerce '
             "Department must send Congress the application. The file has to certify that US customers will not wait longer as a "
             f'result, and that shipments of the chip to China and Macau will be no more than {s6["china_share_of_us_shipments_cap_pct"]} '
             "percent of those shipped to customers in the United States."],
            ["Allies and chipmaking equipment",
             "Commerce must list the “key chokepoint” equipment for making advanced chips. Commerce and the State Department "
             "then seek agreements with the allied countries that supply it, and must certify, country by country, whether the "
             "ally’s controls match. Where they do not, US rules are to extend to that equipment."],
            ["Checks against diversion",
             "Commerce must require covered chip products that are exported to be secured by a “chip security mechanism,” a way "
             "of verifying that a chip has not been illegally diverted."],
            ["Enforcement and licensing",
             f'The maximum civil penalty rises from {usd(s6["civil_penalty_from_usd"])} to {usd(s6["civil_penalty_to_usd"])}, or from '
             f'{s6["civil_penalty_multiple_from"]} to {s6["civil_penalty_multiple_to"]} the value of the transaction. Cases can be '
             f'brought for {s6["limitation_years"]} years after a violation. Commerce is to station at least '
             f'{s6["export_control_officers"]} export control officers at US posts abroad, and is given a target of '
             f'{s6["license_decision_target_days"]} days to decide a license application.'],
        ], (24, 76))

    if s6["chip_security_rule_years"] != 1:
        raise SystemExit("Table 3 says the chip security rule is due in one year; the data no longer does")
    t["clocks"] = table(
        3, "Deadlines in S. 6088 that this report tracks. Each runs from the day the Act becomes law.",
        ["Due", "What falls due", "Who acts"],
        [
            [f'{s6["remote_access_rule_days"]} days', "Final rules requiring a license for a person tied to a country of concern to "
             "gain access to covered chips, above a level of computing power that Commerce sets. This is the rule on remote access.", "Commerce"],
            [f'{s6["equipment_list_days"]} days', "A list, sent to Congress, of the key chokepoint equipment for making advanced chips.",
             "Commerce, with State"],
            [f'{s6["equipment_rule_days"]} days', "A certification for each allied supplier country on whether its controls match, and "
             "rules extending US controls where they do not.", "Commerce and State"],
            [f'{s6["strategy_days"]} days', "A strategy sent to Congress, which the Act calls the American Artificial Intelligence Victory Strategy.",
             "Commerce"],
            ["One year", "A requirement that covered chip products that are exported be secured by a chip security mechanism.",
             "Commerce, with State, Defense and Energy"],
        ], (12, 62, 26), nowrap=(0,))

    cr, ends = CB["credit_48d"], CB["congress_ends"]
    t["choices"] = table(
        4, "Choices the texts and the record name, and when each falls due. The tenth day for each bill is this report’s count.",
        ["Who decides", "The choice", "Falls due"],
        [
            ["Firms planning a chip plant", "Whether construction begins in time to qualify for the tax credit.",
             long_date(cr["closes_to_construction_beginning_after"])],
            ["The President", "On S. 6088: sign it, return it to Congress with objections, or do neither.", long_date(s6["tenth_day"])],
            ["The President", "On H.R. 6207: the same three options.", long_date(CB["hr6207"]["tenth_day"])],
            ["Congress", "Whether to act on any of the six measures in committee before they expire, and when to adjourn.",
             f"Noon, {long_date(ends)}"],
            ["Members of the next Congress", "Which of the six measures to introduce again.", f"After {long_date(ends)}"],
            ["The Commerce Department, if S. 6088 becomes law", "Which chipmaking equipment to list as a key chokepoint, and which licenses "
             "to approve for covered chips below the line for refusal.", f'The list: {s6["equipment_list_days"]} days after enactment. Licenses: case by case'],
            ["Allied supplier countries, if S. 6088 becomes law", "Whether to match US controls on that equipment.",
             f'Before the certification, {s6["equipment_rule_days"]} days after enactment'],
        ], (27, 45, 28))
    return t


# ---------------------------------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------------------------------
def contents(heads, pages):
    """The list of sections on the first page. The page numbers come from a first printing."""
    items = []
    for sid, n, text in heads:
        if sid == "brief":
            continue
        pg = f'<span class="pg">{pages[sid]}</span>' if pages else ""
        items.append(f'<li><a href="#{sid}"><span class="n">{n or ""}</span><span class="t">{text}</span><i></i>{pg}</a></li>')
    return f'<nav class="contents" aria-label="Contents"><p class="contents-label">Contents</p><ol>{"".join(items)}</ol></nav>'


def assemble(pages=None):
    body = (ROOT / "content" / "report.html").read_text(encoding="utf-8")
    t = tables()
    figs = {"stages": fig_stages, "chain": fig_chain, "calendar": fig_calendar}
    body = re.sub(r"\{\{fig:([a-z]+)\}\}", lambda m: figs[m.group(1)](), body)
    body = re.sub(r"\{\{table:([a-z]+)\}\}", lambda m: t[m.group(1)], body)
    body = body.replace("{{tiles}}", tiles())
    body = re.sub(r"\{\{status:([a-z0-9]+)\}\}", lambda m: bill_status(BILLS[m.group(1)]), body)
    body = re.sub(r"\{\{where:([a-z0-9]+)\}\}", lambda m: bill_status(BILLS[m.group(1)], short=True), body)
    body = body.replace("{{asof}}", long_date(CB["as_of"]))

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

    notes = ['<section class="sources">', '<h2 data-id="sources" unnumbered>Sources</h2>',
             f'<p>Numbered in the order they are first cited. Each bill was read on Congress.gov on {long_date(CB["as_of"])}: '
             "the text, and the record of actions for where it stands.</p>", "<ol>"]
    for i, key in enumerate(order, 1):
        s = source(key)
        via = f' {VIA[s["via"]]}' if s.get("via") else ""
        notes.append(f'<li id="src-{i}"><p>{s["text"]}{via} <span class="kind">{REPORT_TIERS[s["tier"]]}</span></p>'
                     f'<p class="where"><a href="{esc(s["url"])}">{shown_url(s["url"])}</a></p></li>')
    notes.append("</ol>")
    notes.append(f'<p class="colophon">{TITLE}. A report from the Techno Economic Diffusion research guide, '
                 f'<a href="{GUIDE_URL}">{shown_url(GUIDE_URL)}</a>. The bills were read on {long_date(CB["as_of"])}. '
                 "Check each one on Congress.gov before relying on what is written here.</p>")
    notes.append("</section>")
    body = body.replace("{{sources}}", "\n".join(notes))

    # Section numbers and cross-references
    sec, where, heads = 0, {}, []

    def heading(m):
        nonlocal sec
        sid, unnumbered, text = m.group(1), m.group(2), m.group(3)
        if sid in where:
            raise SystemExit(f"two headings share the id {sid}")
        if unnumbered:
            where[sid] = f"“{text}”"
            heads.append((sid, None, text))
            return f'<h2 id="{sid}">{text}</h2>'
        sec += 1
        where[sid] = f"section {sec}"
        heads.append((sid, sec, text))
        return f'<h2 id="{sid}"><span class="n">{sec}</span> {text}</h2>'
    body = re.sub(r'<h2 data-id="([a-z-]+)"( unnumbered)?>(.*?)</h2>', heading, body)

    def ref(m):
        if m.group(2) not in where:
            raise SystemExit(f"cross-reference to a heading that does not exist: {m.group(2)}")
        label = where[m.group(2)]
        return label[0].upper() + label[1:] if m.group(1) == "Ref" else label
    body = re.sub(r"\{\{(ref|Ref):([a-z-]+)\}\}", ref, body)
    body = body.replace("{{contents}}", contents(heads, pages))

    left = re.findall(r"\{\{[^}]+\}\}", body)
    if left:
        raise SystemExit(f"unfilled markers: {left}")
    for kind, ids, caps in (
        ("figure", re.findall(r'<figure id="fig-(\d+)"', body), re.findall(r"<figcaption>Figure (\d+)\.", body)),
        ("table", re.findall(r'id="table-(\d+)"', body), re.findall(r"<caption><b>Table (\d+)\.", body)),
    ):
        if ids != [str(i) for i in range(1, len(ids) + 1)] or caps != ids:
            raise SystemExit(f"{kind} numbers out of order: ids {ids}, captions {caps}")
    return body, order, heads


def checks(body):
    """Sentences in the report that depend on the data. The script stops where one no longer holds."""
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))
    ms = CB["measures"]
    s6, h6, cr = CB["s6088"], CB["hr6207"], CB["credit_48d"]
    sent = [m for m in ms if reach(m) >= 4]
    waiting = [m for m in ms if reach(m) == 1]
    build_ms = [m for m in ms if m["group"] == "build"]
    count = lambda group: sum(1 for m in waiting if m["group"] == group)
    chips, funds = D["chips"], dict(D["chips"]["funds"])
    # The sentences the report shares with the guide's chapter are checked by the guide's own list.
    shared = dict(build.bill_facts())
    skip = {"bills: how many moved", "S. 6088 thresholds", "S. 6088 notice", "S. 6088 China share", "S. 6088 penalty",
            "S. 6088 enforcement", "S. 6088 clocks"}          # in Tables 2 and 3, which are written from the data
    facts = [(name, s) for name, s in shared.items() if name not in skip]
    facts += [
        ("two reached the President", "Two of the eight measures reached the President, and both restrict."
            if len(ms) == 8 and len(sent) == 2 and all(m["group"] == "restrict" for m in sent) else None),
        ("no signature on either", f'On {long_date(CB["as_of"])} Congress.gov recorded no signature on either.'
            if len(sent) == 2 and not any(m["outcome"] for m in ms) else None),
        ("no signature on S. 6088", f'On {long_date(CB["as_of"])} Congress.gov recorded no signature.'
            if not BILLS["s6088"]["outcome"] else None),
        ("three that build", "The three measures that would build did not move."
            if len(build_ms) == 3 and all(reach(m) == 1 for m in build_ms) else None),
        ("credit in brief", f'begins after {long_date(cr["closes_to_construction_beginning_after"])}. S. 5809 would move that date to '
                            f'{long_date(cr["s5809_would_move_that_to"])}, and has seen no action since it was introduced.'
            if reach(BILLS["s5809"]) == 1 else None),
        ("the four deadlines", f'{day(cr["closes_to_construction_beginning_after"])} for the credit, {day(s6["tenth_day"])} and '
                               f'{day(h6["tenth_day"])} for the President’s ten days on the two bills, and {day(CB["congress_ends"])}, when'),
        ("what did not move", "Six measures were still in the committee they were first referred to. Three of them would build "
                              "capacity at home. Two would restrict further. One is about consumer prices."
            if len(waiting) == 6 and (count("build"), count("restrict"), count("other")) == (3, 2, 1) else None),
        ("the chain, sorted", "Both measures that reached the President restrict. The three that would add plants, trained people "
                              "or investment were still where they were introduced."
            if len(sent) == 2 and all(m["group"] == "restrict" for m in sent) and all(reach(m) == 1 for m in build_ms) else None),
        ("jobs", f'{D["chips_status"]["jobs_that_could_go_unfilled"]:,} new semiconductor jobs could go unfilled'),
        ("workforce fund", f'${funds["National Science Foundation: workforce and education"]} billion of its ${chips["total"]} billion'),
    ]
    bad = [(name, s) for name, s in facts if s is None or s not in text]
    for name, s in bad:
        print("  the report does not say:", name, "->", s)
    if bad:
        raise SystemExit(f"{len(bad)} sentence(s) in the report do not match the data")
    return len(facts)


PAGE_CSS = """
@page {{
  size: Letter; margin: 0.72in 0.85in 0.85in;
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
        t = re.sub(r"\b(Table|Figure|[Ss]ection|Step|Group) (?=[\dD])", rf"\1{nb}", t)
        t = re.sub(r"(\d{3}) to (?=\d\b)", rf"\1{nb}to{nb}", t)            # a vote, as in 331 to 0
        return t
    parts = re.split(r"(<[^>]+>)", text)
    return "".join(part if i % 2 else fix(part) for i, part in enumerate(parts))


def page(body):
    css = (ROOT / "site" / "report.css").read_text(encoding="utf-8")
    css += PAGE_CSS.format(title=TITLE, as_of=long_date(CB["as_of"]))
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>{TITLE}</title>\n'
            f'<meta name="author" content="Ben Petrihos">\n<style>\n{css}</style>\n</head>\n<body>\n{typeset(body)}\n</body>\n</html>\n')


def chrome():
    names = [os.environ.get("CHROME"), "google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "chrome",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for name in names:
        if name and (shutil.which(name) or Path(name).exists()):
            return shutil.which(name) or name
    raise SystemExit("Chrome or Chromium is needed to print the report to PDF. Install one, or set CHROME to its path.")


def headings(body):
    """Every section and subsection heading in order: its level, its id and its title in plain words."""
    found = []
    for level, attrs, inner in re.findall(r"<h([23])([^>]*)>(.*?)</h\1>", body, flags=re.S):
        sid = re.search(r'id="([a-z-]+)"', attrs)
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", inner))).strip()
        found.append((int(level), sid.group(1) if sid else None, title))
    return found


def render(page_html, pdf, heads):
    """Print the page to PDF. Returns the number of pages and, with PyMuPDF, the page each section starts on."""
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "report.html"
        src.write_text(page_html, encoding="utf-8")
        out = Path(tmp) / "report.pdf"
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
        pages, starts = None, None
        try:
            import pymupdf
        except ImportError:
            shutil.copy(out, pdf)
        else:
            doc = pymupdf.open(out)
            pages = doc.page_count
            # Chrome makes a bookmark of every heading. Give each its plain title: the printed heading
            # may be set in capitals, wrap over two lines or carry its number with no space after it.
            marks = doc.get_toc()
            if [m[0] for m in marks] == [1] + [level for level, _, _ in heads]:
                starts = {sid: m[2] for (level, sid, _), m in zip(heads, marks[1:]) if level == 2}
                marks[0][1] = TITLE
                for (_, _, title), m in zip(heads, marks[1:]):
                    m[1] = title
                doc.set_toc(marks)
            doc.set_metadata(dict(
                title=f"{TITLE}: Eight Measures on Semiconductor Chips before the {CB['congress']}th Congress",
                author="Ben Petrihos", subject=f"Information as of {long_date(CB['as_of'])}. Prepared for the Statecraft Simulations Group.",
                keywords="semiconductors, export controls, CHIPS Act, Congress, techno economic diffusion",
                creator="Techno Economic Diffusion research guide", producer=doc.metadata.get("producer") or ""))
            doc.save(pdf, garbage=3, deflate=True)
            doc.close()
        if pages is None:
            pages = len(re.findall(rb"/Type\s*/Page\b", pdf.read_bytes()))
        return pages, starts


def main():
    body, order, heads = assemble()
    checked = checks(body)
    pdf = ROOT / "content" / build.REPORT_PDF
    if "--html" in sys.argv:                          # the page as Chrome prints it, to open in a browser
        preview = ROOT / "report_preview.html"
        preview.write_text(page(body), encoding="utf-8")
        print(f"wrote {preview.name}")
        return
    pages, starts = render(page(body), pdf, headings(body))
    if starts:                                        # print again, with the page numbers in the contents
        body = assemble(starts)[0]
        pages, again = render(page(body), pdf, headings(body))
        if again != starts:
            raise SystemExit("the sections moved between the two printings; the contents would give the wrong pages")
    stamp = dict(pdf=build.REPORT_PDF, as_of=CB["as_of"], pages=pages, cites=order)
    stamp["fingerprint"] = build.report_fingerprint(order)
    (ROOT / "content" / "report.json").write_text(json.dumps(stamp, indent=1) + "\n", encoding="utf-8")
    print(f"wrote content/{build.REPORT_PDF}  ({pages} pages, {pdf.stat().st_size / 1024:.0f} KB, {len(order)} sources, "
          f"{checked} sentences checked against the data)")


if __name__ == "__main__":
    main()
