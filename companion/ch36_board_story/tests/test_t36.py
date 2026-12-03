"""Isolated tests for the Chapter 36 additions (synthetic fixtures, seed 20261201; no model is called)."""
import datetime as dt, json, math, os, random, re, sys
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import t36_data as D
import t36_pack as PK
import t36_kri as K
import t36_hcd as H
import t36_genai as G

SRC = os.path.join(HERE, "..", "..", "sources")
ROWS = D.employees()
END = D.FY_END
PACK = PK.bind(D.PACK_NUMBERS, D.RECORDS, D.BASE_CASE_WEIGHT)
PAGES = dict({p: "present" for p in D.PAGES_REQUIRED}, named_human_scope="two systems; five promised")


# ---------- board pack ----------
def test_only_measured_numbers_reach_page_two():
    assert [r["id"] for r in PACK if r["page"] == 2] == ["N01", "N02", "N03", "N04"]
    assert all(r["weight"] == 0.0 for r in PACK if r["page"] == 3)

def test_unknown_status_weighs_zero():
    for s in ("synthetic", "projection", "illustrative", "anything"):
        assert D.BASE_CASE_WEIGHT.get(s, 0.0) == 0.0

def test_clean_pack_has_no_problems():
    assert PK.pack_problems(PACK, D.RECORDS, PAGES, D.PAGES_REQUIRED) == []

def test_changed_record_after_freeze_is_caught():
    probs = PK.pack_problems(PACK, D.RECORDS_AT_MEETING, PAGES, D.PAGES_REQUIRED)
    assert probs == ["P4 N05 record rec/au_formats changed after the pack was frozen"]

def test_missing_page_and_missing_scope_line():
    pages = {k: v for k, v in PAGES.items() if k != "incidents"}
    assert "P1 missing page: incidents" in PK.pack_problems(PACK, D.RECORDS, pages, D.PAGES_REQUIRED)
    pages = dict(PAGES, named_human_scope="0 this week")
    assert any(p.startswith("P5") for p in PK.pack_problems(PACK, D.RECORDS, pages, D.PAGES_REQUIRED))

def test_hand_placed_number_on_page_two_is_caught():
    bad = [dict(r, page=2) if r["id"] == "N10" else r for r in PACK]
    assert "P2 N10 on page 2 with status claimed" in PK.pack_problems(bad, D.RECORDS, PAGES, D.PAGES_REQUIRED)

def test_page_three_needs_an_owner():
    bad = [dict(r, owner="") if r["id"] == "N09" else r for r in PACK]
    assert any(p.startswith("P3 N09") for p in PK.pack_problems(bad, D.RECORDS, PAGES, D.PAGES_REQUIRED))

def test_regrade_moves_page_with_status():
    nxt = [(n, l, "measured" if n == "N05" else s, r, o) for n, l, s, r, o in D.PACK_NUMBERS]
    assert PK.regrades(PACK, PK.bind(nxt, D.RECORDS, D.BASE_CASE_WEIGHT)) == [("N05", "synthetic", "measured", 3, 2)]
    assert PK.regrades(PACK, PACK) == []

def test_record_hash_is_stable_and_sensitive():
    assert PK.record_hash("a") == PK.record_hash("a") and PK.record_hash("a") != PK.record_hash("a ")
    assert len({r["sha"] for r in PACK}) == len(PACK)

def test_pack_numbers_are_the_chapter_s_named_ten():
    assert len(D.PACK_NUMBERS) == 10
    assert sum(1 for x in D.PACK_NUMBERS if x[2] == "measured") == 4


# ---------- what a zero is worth ----------
def test_zero_upper_bound_matches_definition():
    n = 105850; ub = K.zero_upper_bound(n)
    assert abs((1 - ub) ** n - 0.05) < 1e-9

def test_rule_of_three_close_for_large_n():
    for n, tol in ((1000, 0.01), (30000, 0.003), (105850, 0.003)):
        assert abs(K.zero_upper_bound(n) - 3 / n) / (3 / n) < tol

def test_trials_to_rule_out_is_minimal():
    n = K.trials_to_rule_out(1e-4)
    assert K.zero_upper_bound(n) < 1e-4 <= K.zero_upper_bound(n - 1)
    assert n == 29956

def test_weeks_and_denominator():
    weeks = ((D.ZERO_END - D.ZERO_START).days // 7) + 1
    assert weeks == 73 and weeks * D.IN_SCOPE_PER_WEEK == 105850
    assert D.ZERO_START.weekday() == D.ZERO_END.weekday() == 0

def test_coverage_share():
    assert round(K.coverage(1450, 2300), 3) == 0.387
    assert K.coverage(1, 0) == 1.0

def test_bound_meaning_by_simulation():
    """If the true rate is at or above the bound, a run of n zeros happens at most 5% of the time."""
    n = 3000; ub = K.zero_upper_bound(n)
    for p in (ub, 1.2e-3, 2e-3):
        assert (1 - p) ** n <= 0.05 + 1e-12
    rng = random.Random(D.SEED); p = 1.2e-3
    zeros = sum(not any(rng.random() < p for _ in range(n)) for _ in range(400))
    assert zeros / 400 < 0.06


# ---------- when a count is a signal ----------
def test_u_chart_flags_only_2027q4_by_record():
    u = K.u_chart(D.REVERSALS, D.ACTIONS)
    assert [D.QUARTERS[i] for i, r in enumerate(u) if r["signal"]] == ["2027Q4"]

def test_u_chart_by_cause_flags_nothing():
    assert not any(r["signal"] for r in K.u_chart(D.CAUSES, D.ACTIONS))

def test_u_chart_limits_narrow_with_exposure():
    u = K.u_chart(D.REVERSALS, D.ACTIONS)
    widths = [r["ucl"] - r["lcl"] for r in u]
    assert widths == sorted(widths, reverse=True)

def test_inc_2027_031_is_inside_2027q4():
    i = D.QUARTERS.index("2027Q4")
    assert D.REVERSALS[i] - 37 == 15 and D.CAUSES[i] >= 1

def test_poisson_tail_basics():
    assert K.poisson_tail(0, 3.2) == pytest.approx(1.0)
    assert K.poisson_tail(1, 2.0) == pytest.approx(1 - math.exp(-2))

def test_leave_one_out_values():
    i = D.QUARTERS.index("2027Q4")
    assert K.leave_one_out(D.REVERSALS, D.ACTIONS, i) < 1e-10
    assert 0.1 < K.leave_one_out(D.CAUSES, D.ACTIONS, i) < 0.2


# ---------- human capital numbers ----------
def test_headcount_matches_chapter_34_regions():
    c = H.headcount_by(ROWS, END, "country")
    assert sum(c.values()) == 38000
    assert c["US"] + c["CA"] == 24600 and c["UK"] == 7100 and c["NL"] + c["DE"] == 2000
    assert c["AU"] + c["SG"] == 1800 and c["IN"] == 1400 and c["AE"] + c["SA"] == 1100

def test_ten_countries_all_at_least_fifty():
    c = H.headcount_by(ROWS, END, "country")
    assert len(c) == 10 and min(c.values()) >= 50

def test_gender_breakdown_adds_up():
    g = H.headcount_by(ROWS, END, "gender")
    assert set(g) <= {"M", "F", "O", "NR"} and sum(g.values()) == 38000

def test_turnover_uses_s1_reasons_only():
    leavers, avg, rate = H.turnover_permanent(ROWS, D.FY_START, END, "ends")
    perm_end_temp = sum(1 for r in ROWS if r["contract"] == "permanent" and r["reason"] == "end_of_temporary")
    all_perm_leavers = sum(1 for r in ROWS if r["contract"] == "permanent" and r["leave"])
    assert leavers == all_perm_leavers - perm_end_temp
    assert rate == pytest.approx(leavers / avg)

def test_turnover_methods_differ_and_are_disclosed():
    a = H.turnover_permanent(ROWS, D.FY_START, END, "ends")
    b = H.turnover_permanent(ROWS, D.FY_START, END, "monthly")
    assert a[0] == b[0] and a[1] != b[1]

def test_turnover_toy_example():
    d = dt.date
    toy = [{"start": d(2020, 1, 1), "leave": None, "contract": "permanent", "reason": None} for _ in range(9)]
    toy.append({"start": d(2020, 1, 1), "leave": d(2027, 6, 30), "contract": "permanent", "reason": "voluntary"})
    leavers, avg, rate = H.turnover_permanent(toy, d(2027, 1, 1), d(2027, 12, 31), "ends")
    assert (leavers, avg) == (1, 9.5) and rate == pytest.approx(1 / 9.5)

def test_gender_pay_gap_toy():
    d = dt.date
    toy = [{"start": d(2020, 1, 1), "leave": None, "gender": "M", "hourly": 20.0},
           {"start": d(2020, 1, 1), "leave": None, "gender": "M", "hourly": 30.0},
           {"start": d(2020, 1, 1), "leave": None, "gender": "F", "hourly": 20.0},
           {"start": d(2020, 1, 1), "leave": None, "gender": "O", "hourly": 99.0}]
    assert H.gender_pay_gap(toy, d(2027, 12, 31)) == pytest.approx(0.2)

def test_remuneration_ratio_excludes_the_top_earner_from_the_median():
    d = dt.date
    toy = [{"start": d(2020, 1, 1), "leave": None, "annual": a} for a in (1000.0, 10.0, 20.0, 30.0)]
    assert H.remuneration_ratio(toy, d(2027, 12, 31)) == pytest.approx(50.0)

def test_fte_gap():
    hc, fte = H.fte_gap(ROWS, END)
    assert hc == 38000 and fte < hc

def test_suppression_hides_small_cells_and_a_complement():
    t = {"SG": {"M": 120, "F": 75, "O": 2, "NR": 3}, "US": {"M": 13000, "F": 7500, "O": 1}}
    s = H.suppress(t, 10)
    assert s["SG"]["O"] is None and s["SG"]["NR"] is None and s["SG"]["M"] == 120
    assert s["US"]["O"] is None and sum(v is None for v in s["US"].values()) == 2

def test_suppressed_cell_cannot_be_recovered_from_row_total():
    t = {"AE": {"M": 500, "F": 195, "O": 0, "NR": 5}}
    s = H.suppress(t, 10)
    hidden = [k for k, v in s["AE"].items() if v is None]
    assert len(hidden) >= 2

def test_iso_area_names_are_the_eleven_from_the_abstract():
    assert len(H.ISO30414_AREAS) == 11 and len(set(H.ISO30414_AREAS)) == 11
    assert set(H.AREA_OF.values()) <= set(H.ISO30414_AREAS)
    assert len(H.area_gaps()) == 6

def test_no_individual_level_output():
    out = open(os.path.join(HERE, "outputs", "t36_output.txt"), encoding="utf-8").read()
    assert not re.search(r"\bE\d{5}\b", out)


# ---------- NIST AI 600-1 crosswalk ----------
NIST = open(os.path.join(SRC, "nist600_flow.txt"), encoding="utf-8").read()

def test_every_quotation_in_saved_text():
    assert all(G.quotes_found(D.CROSSWALK, NIST).values())

def test_a_changed_quotation_fails():
    bad = [("X", "Evaluate claims of model capabilities using anecdotes.", "", "", "gap")]
    assert G.quotes_found(bad, NIST) == {"X": False}

def test_action_ids_exist_in_text():
    for a, *_ in D.CROSSWALK:
        assert re.search(r"\b" + re.escape(a) + r"\b", NIST), a

def test_tally_and_no_operating_evidence():
    assert G.tally(D.CROSSWALK) == {"mapped": 6, "partial": 5, "gap": 1}
    assert G.operating_evidence(D.CROSSWALK) == []

def test_twelve_risk_names_match_section_2():
    t = G.norm(NIST)
    assert len(D.RISKS_600_1) == 12
    for name, *_ in D.RISKS_600_1:
        assert G.norm(name) in t, name

def test_profile_date_and_identifier():
    assert "July 2024" in NIST and "NIST AI 600-1" in NIST


# ---------- sources for 6.1 and 6.4 ----------
def test_esrs_s1_turnover_and_pay_gap_text():
    t = " ".join(open(os.path.join(SRC, "esrs_s1_simplified.txt"), encoding="utf-8").read().split())
    assert "divide the number of employees who leave voluntarily or due to dismissal, retirement or death in service by the average employee headcount" in t
    assert "expressed as a percentage of the average pay level of male employees" in t
    assert "the ten largest countries in terms of employee numbers" in t

def test_sec_item_101_text():
    t = " ".join(open(os.path.join(SRC, "ecfr_229_101.txt"), encoding="utf-8").read().split())
    assert "A description of the registrant's human capital resources, including the number of persons employed by the registrant" in t
