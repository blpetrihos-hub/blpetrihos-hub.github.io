"""Write data/data.json: every number this guide charts or quotes, with where it came from.

    python data/make_data.py

Nothing here is new data. Each number is copied from one of the two companion papers, which took it
from the official source named beside it:

  TPNA  Technology Policy as Statecraft (information as of December 4, 2026)
        https://blpetrihos-hub.github.io/technology-policy-net-assessment/
  FA    Aid and Investment as Statecraft (information as of December 11, 2026)
        https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/

The TPNA numbers are typed in below from the paper and its figures/make_figures.py. The FA numbers are
read from that brief's own data file, which sits in the next folder of this repository, so the two sites
cannot drift apart. The script stops if the pieces do not add up.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]                      # techno-economic-diffusion/
FA_FILE = SITE.parent / "foreign-assistance-fdi-assessment" / "data" / "data.json"

TPNA_URL = "https://blpetrihos-hub.github.io/technology-policy-net-assessment/"
FA_URL = "https://blpetrihos-hub.github.io/foreign-assistance-fdi-assessment/"


def check(ok, message):
    if not ok:
        raise SystemExit("data check failed: " + message)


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
            "note": "Numbers behind the figures and text of the Techno Economic Diffusion research guide. All are copied from the two companion papers, which name the official source of each.",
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
    }
    (HERE / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote data/data.json ({(HERE / 'data.json').stat().st_size / 1024:.0f} KB), 9 checks passed")


if __name__ == "__main__":
    main()
