"""Write data/data.json: every number this guide charts or quotes, with where it came from.

    python data/make_data.py

Outside the chip_bills block, nothing here is new data. Each number is copied from one of the two
companion papers, which took it from the official source named beside it:

  TPNA  Technology Policy as Statecraft (information as of December 4, 2026)
        https://blpetrihos-hub.github.io/technology-policy-net-assessment/
  FA    Aid and Investment as Statecraft (information as of December 11, 2026)
        https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/

The TPNA numbers are typed in below from the paper and its figures/make_figures.py. The FA numbers are
read from that brief's own data file, which sits in the next folder of this repository, so the two sites
cannot drift apart. The script stops if the pieces do not add up.

The chip_bills block is the one part the guide read for itself: the chip measures before Congress in
December 2026, taken from each bill's record and text on Congress.gov on the date in AS_OF. To bring
it up to date, reread each record, change the steps and the outcome of any measure that moved, and
set AS_OF. The text, the table and the three figures of that chapter are then rebuilt from it, and
build.py stops wherever a sentence no longer matches.
"""
import json
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]                      # techno-economic-diffusion/
FA_FILE = SITE.parent / "foreign-assistance-fdi-assessment" / "data" / "data.json"

TPNA_URL = "https://blpetrihos-hub.github.io/technology-policy-net-assessment/"
FA_URL = "https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/"


CHECKS = 0


def check(ok, message):
    global CHECKS
    CHECKS += 1
    if not ok:
        raise SystemExit("data check failed: " + message)


def tenth_day(presented):
    """The last of the ten days, Sundays excepted, that the Constitution gives a President to act on a bill."""
    d, left = date.fromisoformat(presented), 10
    while left:
        d += timedelta(days=1)
        if d.weekday() != 6:
            left -= 1
    return d.isoformat()


def chip_bills():
    """Chip measures before the 119th Congress in December 2026, from Congress.gov."""
    AS_OF = "2026-12-25"
    cg = "https://www.congress.gov/bill/119th-congress/"
    # steps: the date each step was reached, in the order of `stages`. A bill still in committee has one.
    # outcome: None while a bill is with the President or in Congress; otherwise
    #          {"kind": "signed" | "unsigned" | "vetoed", "date": ..., "public_law": ...}.
    measures = [
        dict(id="s6088", number="S. 6088", name="Export Controls Modernization Act of 2026",
             sponsor="Sen. Tom Cotton (R-AR)", steps=["2026-12-20", "2026-12-20", "2026-12-21", "2026-12-21"],
             where=None, group="restrict", chain="invention", outcome=None,
             does="Requires a license to export advanced AI chips to buyers tied to countries of concern and orders "
                  "the most capable ones refused; presses allies to match US controls on chipmaking equipment; "
                  "requires checks that exported chips have not been diverted; raises penalties.",
             url=cg + "senate-bill/6088"),
        dict(id="hr6207", number="H.R. 6207", name="Chip EQUIP Act",
             sponsor="Rep. Zoe Lofgren (D-CA)", steps=["2025-11-20", "2026-12-14", "2026-12-16", "2026-12-22"],
             where=None, group="restrict", chain="diffusion", outcome=None,
             does="Bars projects funded under the CHIPS Act from buying finished chipmaking equipment made by "
                  "foreign entities of concern, for 10 years from each funding agreement, with waivers.",
             url=cg + "house-bill/6207"),
        dict(id="s5933", number="S. 5933", name="CROSSTALK Act",
             sponsor="Sen. Pete Ricketts (R-NE), with Sen. Coons", steps=["2026-12-11"],
             where="Senate Foreign Relations Committee", group="restrict", chain="invention", outcome=None,
             does="Directs the State Department to seek agreements with partner countries, and to train them, "
                  "to stop advanced chips being diverted.",
             url=cg + "senate-bill/5933"),
        dict(id="s5950", number="S. 5950", name="No AI Chips to China Act of 2026",
             sponsor="Sen. Josh Hawley (R-MO)", steps=["2026-12-14"],
             where="Senate Banking, Housing, and Urban Affairs Committee", group="restrict", chain="invention", outcome=None,
             does="Prohibits exporting AI technology, chips included, to China, and bars US persons from AI "
                  "research there or with Chinese entities of concern.",
             url=cg + "senate-bill/5950"),
        dict(id="s5809", number="S. 5809", name="A bill to extend the advanced manufacturing investment credit",
             sponsor="Sen. John Cornyn (R-TX), with Sen. Kelly", steps=["2026-11-19"],
             where="Senate Finance Committee", group="build", chain="diffusion", outcome=None,
             does="Moves the end of the 35 percent tax credit for building chip plants from December 31, 2026 "
                  "to December 31, 2031.",
             url=cg + "senate-bill/5809"),
        dict(id="s4810", number="S. 4810", name="CHIPS Training in America Act of 2026",
             sponsor="Sen. Mark Kelly (D-AZ), with Sen. Budd", steps=["2026-06-17"],
             where="Senate Commerce, Science, and Transportation Committee", group="build", chain="diffusion", outcome=None,
             does="Sets up grants of up to $7 million each, matched at least one for one, for chip workforce programs "
                  "at two-year colleges and vocational schools, paid from the CHIPS Act’s existing workforce fund; "
                  "requires a five-year national strategy for the chip workforce.",
             url=cg + "senate-bill/4810"),
        dict(id="s5835", number="S. 5835", name="Securing Semiconductor Supply Chains Act of 2025",
             sponsor="Sen. Gary Peters (D-MI), with Sen. Blackburn", steps=["2026-12-01"],
             where="Senate Commerce, Science, and Transportation Committee", group="build", chain="diffusion", outcome=None,
             does="Directs the Commerce Department’s SelectUSA program to work with state agencies on drawing "
                  "foreign investment into US chip manufacturing. Authorizes no new money.",
             url=cg + "senate-bill/5835"),
        dict(id="hr11466", number="H.R. 11466", name="Everyday Electronics Affordability Act of 2026",
             sponsor="Rep. George Whitesides (D-CA)", steps=["2026-12-15"],
             where="House Ways and Means Committee", group="other", chain=None, outcome=None,
             does="Taxes sales of certain AI chips, at 8 percent in 2027, to pay for a credit of up to $200 on "
                  "consumer devices when memory prices run above a benchmark.",
             url=cg + "house-bill/11466"),
    ]
    # A short name for the chart rows and one line on what each measure does for the chain map.
    labels = {
        "s6088": ("Export controls package", "Licenses and refusals for advanced AI chips, and allied controls on chipmaking equipment"),
        "hr6207": ("Chip EQUIP Act", "No equipment from foreign entities of concern in plants funded under the CHIPS Act"),
        "s5933": ("CROSSTALK Act", "Agreements with partner countries to stop chip diversion"),
        "s5950": ("No AI Chips to China Act", "A ban on exporting AI technology, chips included, to China"),
        "s5809": ("Plant tax credit extension", "Five more years of the tax credit for building chip plants"),
        "s4810": ("CHIPS Training in America Act", "Training grants and a national strategy for the chip workforce"),
        "s5835": ("Securing Semiconductor Supply Chains Act", "Drawing foreign investment into US chip manufacturing"),
        "hr11466": ("Everyday Electronics Affordability Act", "A tax on AI chips to pay for a credit on consumer devices"),
    }
    for m in measures:
        m["short"], m["gloss"] = labels[m["id"]]
    by_id = {m["id"]: m for m in measures}
    calendar = {
        "start": "2026-12-01",
        "end": "2027-01-03",
        # date, what happened or falls due, and whether it is an event or a deadline
        "events": [
            ["2026-12-01", "S. 5835 is introduced", "event"],
            ["2026-12-11", "S. 5933 is introduced", "event"],
            ["2026-12-14", "S. 5950 is introduced, and the House passes H.R. 6207", "event"],
            ["2026-12-15", "H.R. 11466 is introduced", "event"],
            ["2026-12-16", "The Senate passes H.R. 6207", "event"],
            ["2026-12-20", "S. 6088 is introduced and passes the Senate", "event"],
            ["2026-12-21", "The House passes S. 6088, 331 to 0, and it goes to the President", "event"],
            ["2026-12-22", "H.R. 6207 goes to the President", "event"],
            ["2026-12-24", "The President says he will sign S. 6088", "event"],
            ["2026-12-31", "Last day to start building a plant that qualifies for the tax credit", "deadline"],
            ["2027-01-01", "Tenth day for the President to act on S. 6088", "deadline"],
            ["2027-01-02", "Tenth day for the President to act on H.R. 6207", "deadline"],
            ["2027-01-03", "The 119th Congress ends at noon, and bills not enacted expire", "deadline"],
        ],
    }
    out = {
        "as_of": AS_OF,
        "congress": 119,
        "congress_ends": "2027-01-03",
        "stages": ["Introduced", "Passed one chamber", "Passed both chambers", "Sent to the President", "Became law"],
        "groups": {
            "restrict": "Restricts what rivals can buy, or what may be bought from them",
            "build": "Builds plants, skills or investment at home",
            "other": "Neither",
        },
        "measures": measures,
        # S. 6088 as enrolled: the numbers the text quotes.
        "s6088": {
            "house_yeas": 331, "house_nays": 0, "house_roll_call": 382,
            "covered_total_processing_performance": 4800,
            "restricted_total_processing_performance": 21000,
            "restricted_dram_bandwidth_gb_per_second": 6500,
            "notice_to_congress_days": 15,
            "china_share_of_us_shipments_cap_pct": 50,
            "remote_access_rule_days": 60,
            "equipment_list_days": 90,
            "equipment_rule_days": 150,
            "strategy_days": 180,
            "chip_security_rule_years": 1,
            "civil_penalty_from_usd": 300000, "civil_penalty_to_usd": 1200000,
            "civil_penalty_multiple_from": "twice", "civil_penalty_multiple_to": "four times",
            "limitation_years": 10,
            "license_decision_target_days": 90,
            "export_control_officers": 30,
            "presented": by_id["s6088"]["steps"][3],
            "tenth_day": tenth_day(by_id["s6088"]["steps"][3]),
            "president_statement": "2026-12-24",
        },
        "hr6207": {
            "prohibition_years": 10,
            "presented": by_id["hr6207"]["steps"][3],
            "tenth_day": tenth_day(by_id["hr6207"]["steps"][3]),
        },
        # The tax credit for building chip plants, section 48D of the Internal Revenue Code.
        "credit_48d": {
            "rate_pct": 35, "earlier_rate_pct": 25,
            "rate_applies_to_property_placed_in_service_after": "2025-12-31",
            "closes_to_construction_beginning_after": "2026-12-31",
            "s5809_would_move_that_to": "2031-12-31",
        },
        "s4810": {"grant_cap_usd": 7000000, "grant_years": 5, "federal_share_cap_pct": 50, "strategy_years": 5},
        "hr11466": {"tax_rate_2027_pct": 8, "credit_cap_per_device_usd": 200},
        "calendar": calendar,
        "source": "Congress.gov: the record and text of each bill; 26 U.S.C. 48D; NBC News, December 24, 2026",
        "read_on": AS_OF,
    }

    ids = [m["id"] for m in measures]
    check(len(set(ids)) == len(ids), "two chip measures share an id")
    for m in measures:
        n = len(m["steps"])
        check(1 <= n <= len(out["stages"]), f'{m["number"]} has an impossible number of steps')
        check(m["steps"] == sorted(m["steps"]), f'{m["number"]}: steps are out of date order')
        check(all(d <= AS_OF for d in m["steps"]), f'{m["number"]}: a step is dated after the as-of date')
        check((m["where"] is None) == (n > 1), f'{m["number"]}: a bill past introduction should not name a committee')
        check(m["group"] in out["groups"], f'{m["number"]}: unknown group')
        check((n == len(out["stages"])) == bool(m["outcome"] and m["outcome"]["kind"] in ("signed", "unsigned")),
              f'{m["number"]}: the last step and the outcome disagree')
    events = calendar["events"]
    dates = [e[0] for e in events]
    check(dates == sorted(dates) and len(set(dates)) == len(dates), "calendar dates are out of order or repeated")
    check(calendar["start"] <= dates[0] and dates[-1] <= calendar["end"], "a calendar date falls outside the strip")
    check(all((e[2] == "deadline") == (e[0] > AS_OF) for e in events) or any(m["outcome"] for m in measures),
          "an event is dated after the as-of date, or a deadline has passed: reread the records and update")
    for m in measures:
        for d in m["steps"]:
            check(not (calendar["start"] <= d <= calendar["end"]) or d in dates,
                  f'{m["number"]}: the step on {d} is missing from the calendar')
    by_date = {e[0]: e[1] for e in events}
    check("S. 6088" in by_date[out["s6088"]["tenth_day"]], "the tenth day for S. 6088 is not where the calendar puts it")
    check("H.R. 6207" in by_date[out["hr6207"]["tenth_day"]], "the tenth day for H.R. 6207 is not where the calendar puts it")
    check(out["credit_48d"]["closes_to_construction_beginning_after"] in by_date, "the credit's last day is missing from the calendar")
    check(out["congress_ends"] == calendar["end"] == dates[-1], "the strip should end when the Congress does")
    return out


def main():
    fa = json.loads(FA_FILE.read_text(encoding="utf-8"))

    # ---- From Technology Policy as Statecraft ------------------------------------------------------
    rd_shares = {
        "unit": "percent of global research and development spending, purchasing power parity",
        "years": [2000, 2010, 2024],
        "series": [
            ["United States", [38.9, 31.2, 29.0]],
            ["China", [4.8, 16.2, 29.6]],
            ["EU-27", [23.6, 21.0, 17.6]],
            ["Japan", [14.3, 10.7, 6.7]],
        ],
        "source": "National Science Board, Science and Engineering Indicators 2026, Figure 23",
        "via": "TPNA, Figure 1",
    }
    chips = {
        "unit": "US$ billion appropriated, fiscal years 2022-2027",
        "total": 52.7,
        "funds": [
            ["Commerce: manufacturing incentives", 39.0],
            ["Commerce: research and development", 11.0],
            ["Defense: CHIPS defense fund", 2.0],
            ["State: international fund (ITSI)", 0.5],
            ["National Science Foundation: workforce and education", 0.2],
        ],
        "source": "Congressional Research Service, R47523",
        "via": "TPNA, Figure 2",
    }
    # Where the CHIPS Act stood in mid-2026, as the companion paper reports it.
    chips_status = {
        "direct_funding_committed_bn": 31.5,
        "projects": 49,
        "companies": 24,
        "disbursed_bn": 13.1,
        "research_awards_canceled_bn": 7.8,
        "research_appropriated_bn": 11.0,
        "jobs_that_could_go_unfilled": 67000,
        "unfilled_share_of_new_jobs_pct": 58,
        "leading_edge_share_2022_pct": 0,
        "leading_edge_goal_2030_pct": 20,
        "subsidy_cost_per_job_per_year_usd": 185000,
        "source": "CRS R49031; GAO-26-109121; GAO-26-107882; Peterson Institute for International Economics",
        "via": "TPNA, section 4 and Table 2",
    }
    refining = {
        "unit": "China's share of world refining or processing, percent",
        "items": [
            # name, value drawn, the IEA's own wording
            ["Battery-grade graphite", 90, "over 90%"],
            ["Magnet rare earth separation", 85, "85%"],
            ["Cobalt refining", 75, "75%"],
            ["Lithium refining", 70, "70%"],
            ["Copper refining capacity", 50, "just under 50%"],
        ],
        "source": "International Energy Agency, Global Critical Minerals Outlook 2026",
        "via": "TPNA, Figure 4",
    }
    strategic_fdi = {
        "ldc_lmic_share_of_strategic_sector_projects_pct": "barely 10",
        "ldc_lmic_share_of_projects_in_other_industries_pct": "more than 20",
        "top3_investor_share_strategic_sectors_pct": 72,
        "top3_investor_share_other_sectors_pct": 27,
        "source": "UNCTAD, World Investment Report 2026",
        "via": "TPNA, section 5",
    }
    itsi = {
        "appropriated_bn": 0.5,
        "made_available_fy2023_2026_mn": 400,
        "obligated_by_june_30_2026_mn": 131,
        "spent_by_june_30_2026_mn": 75,
        "source": "US Department of State, ITSI Fund status of balances, third quarter of fiscal year 2026",
        "via": "TPNA, section 4",
    }
    china_finance = {
        "share_to_low_and_lower_middle_income_2000_pct": 88,
        "share_to_low_and_lower_middle_income_2023_pct": 24,
        "source": "AidData, Chasing China (2025), a research report that is not peer reviewed",
        "via": "TPNA, section 2",
    }

    # ---- From Aid and Investment as Statecraft ------------------------------------------------------
    aid = {
        "unit": "US$ million: [not adjusted for inflation, constant fiscal year 2025 dollars]",
        "years": fa["obl"],
        "source": "ForeignAssistance.gov, dataset updated " + fa["meta"]["fa_updated"],
        "via": "FA, Figure 2",
    }
    cats = dict(zip(fa["cats"], fa["cat"]["2024"]))
    purpose_2024 = {
        "unit": "US$ million committed in fiscal year 2024, constant fiscal year 2025 dollars",
        "items": sorted(cats.items(), key=lambda kv: -kv[1]),
        "total": sum(cats.values()),
        "source": "ForeignAssistance.gov, dataset updated " + fa["meta"]["fa_updated"],
        "via": "FA, Figure 4 and data file",
    }
    investment = {
        "unit": "US$ million owned by US companies abroad at the end of 2025, valued at what was paid",
        "total": fa["usdia_total"],
        "regions": fa["usdia_regions"],
        "industries": fa["usdia_industry"],
        "invested_abroad_2025_bn": fa["fdi_out"]["2025"],
        "source": "Bureau of Economic Analysis, Direct Investment by Country and Industry, 2025; World Bank, World Development Indicators",
        "via": "FA, Figures 3, 6 and 9 and data file",
    }

    # ---- Read for this guide on Congress.gov ---------------------------------------------------------
    bills = chip_bills()

    # ---- Checks ------------------------------------------------------------------------------------
    check(abs(sum(v for _, v in chips["funds"]) - chips["total"]) < 1e-9, "CHIPS Act funds do not sum to the total")
    check(all(len(v) == len(rd_shares["years"]) for _, v in rd_shares["series"]), "a research share series is short")
    check(rd_shares["series"][1][1][-1] > rd_shares["series"][0][1][-1], "China should be above the United States in 2024")
    check(itsi["spent_by_june_30_2026_mn"] < itsi["obligated_by_june_30_2026_mn"] < itsi["made_available_fy2023_2026_mn"], "ITSI balances out of order")
    check(sorted(aid["years"]) == [str(y) for y in range(1946, 2026)], "aid series is not 1946-2025")
    # BEA rounds each row, so the parts can miss the total by a million or two, as in the companion brief.
    check(abs(sum(v for _, v in investment["regions"]) - investment["total"]) <= 2, "investment regions do not sum to the total")
    check(abs(sum(v for _, v in investment["industries"]) - investment["total"]) <= 2, "investment industries do not sum to the total")
    check(abs(purpose_2024["total"] - fa["obl"]["2024"][1]) <= 2, "fiscal year 2024 purposes do not sum to the year's total")
    check(all(a[1] >= b[1] for a, b in zip(refining["items"], refining["items"][1:])), "refining shares are not in order")

    out = {
        "meta": {
            "note": "Numbers behind the figures and text of the Techno Economic Diffusion research guide. All but one block are copied from the two companion papers, which name the official source of each. The chip_bills block was read for this guide on Congress.gov and carries its own date.",
            "companion_papers": {
                "TPNA": {"title": "Technology Policy as Statecraft", "url": TPNA_URL, "information_as_of": "December 4, 2026"},
                "FA": {"title": "Aid and Investment as Statecraft", "url": FA_URL, "information_as_of": "December 11, 2026"},
            },
        },
        "rd_shares": rd_shares,
        "chips": chips,
        "chips_status": chips_status,
        "refining": refining,
        "strategic_fdi": strategic_fdi,
        "itsi": itsi,
        "china_finance": china_finance,
        "aid": aid,
        "purpose_2024": purpose_2024,
        "investment": investment,
        "chip_bills": bills,
    }
    (HERE / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote data/data.json ({(HERE / 'data.json').stat().st_size / 1024:.0f} KB), {CHECKS} checks passed")


if __name__ == "__main__":
    main()
