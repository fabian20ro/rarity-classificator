import pytest
from classificator.loc6_nemotron import request
from classificator.loc6_grammar import prompts


def test_four_blind_requests_preserve_control():
    r = dict(word="mașina", type="V", gender="", human="secret", rarity_level="secret")
    q = prompts(r, dict(word="mașina", code="V", restriction="", inflection=""), ["unelti"])
    assert q["A"] == request(r)
    assert "secret" not in str(q)
    assert q["B"]["state"]["evidence"] == dict(valid_pos=["verb"], probe="a mașina")
    assert q["C"]["state"]["evidence"]["senses"] == ["unelti"]
    assert q["D"]["state"] == q["C"]["state"]
    assert "omograf" in q["D"]["questions"]["ro_score"]["instructions"]


@pytest.mark.parametrize(
    "w,code,inf,res,probe",
    [
        ("apar", "M", "apari", "", "un apar, doi apari"),
        ("ie", "F", "ii", "", "o ie, două ii"),
        ("ou", "N", "ouă", "", "un ou, două ouă"),
        ("buna", "F", "", "S", "numai singular: buna"),
        ("cioareci", "M", "cioareci", "P", "numai plural: cioareci"),
        ("arat", "A", "arată", "", "câmp arat, parcelă arată"),
    ],
)
def test_loc_probes_without_dictionary(w, code, inf, res, probe):
    r = dict(word=w, type="A" if code == "A" else "N", gender="" if code == "A" else code)
    qs = prompts(
        r,
        dict(
            word=w, code=code, inflection=inf, restriction=res, masculine="câmp", feminine="parcelă"
        ),
        [],
    )
    assert qs["B"]["state"]["evidence"]["probe"] == probe
    assert list(qs) == ["A", "B"]


def test_conflicting_context_and_unknown_inflection():
    r = dict(word="masa", type="V", gender="", selected_pos="substantiv feminin")
    assert prompts(r, dict(word="masa", code="V", inflection="", restriction=""), []) == {}
    with pytest.raises(ValueError):
        prompts(
            dict(word="ou", type="N", gender="N"),
            dict(word="ou", code="N", inflection="", restriction=""),
            [],
        )


def test_checkpoint_interruption(tmp_path):
    from classificator.loc6_grammar import execute
    from tests.test_loc6_nemotron import response

    r = dict(word="mașina", type="V", gender="")
    q = prompts(r, dict(word="mașina", code="V", inflection="", restriction=""), ["unelti"])
    calls = []

    def collect(query):
        calls.append(query)
        if len(calls) == 2:
            raise KeyboardInterrupt()
        rec = response(query, len(calls))
        if query == q["B"]:
            rec["response"]["usage"]["input_tokens"] = 405
        return rec

    with pytest.raises(KeyboardInterrupt):
        execute(tmp_path, {"1": q}, lambda qs: [300] * len(qs), collect)
    result = execute(tmp_path, {"1": q}, lambda qs: [300] * len(qs), collect)
    assert calls == [q["A"], q["B"], q["B"], q["C"], q["D"]]
    assert result == {"1": dict.fromkeys("ABCD", 5)}


def test_only_probe_without_senses_has_shorter_wrapper(tmp_path):
    from classificator.loc6_grammar import execute
    from tests.test_loc6_nemotron import response

    q = request(dict(word="apar", type="N", gender="M"))
    with pytest.raises(ValueError):
        execute(tmp_path, {"1": {"A": q}}, lambda qs: [301], lambda q: response(q, 1))


def test_paired_major_errors_and_directional_swaps():
    from classificator.loc6_grammar import metrics

    levels = [5, 4, 1, 3]
    results = [dict(A=a, B=b) for a, b in [(4, 5), (5, 4), (3, 2), (3, 1)]]
    report = metrics(levels, results, "B")
    assert (report["major"], report["fixed"], report["introduced"]) == (1, 1, 1)
    assert report["exact5"] == report["exact4"] == 1
    assert report["five_to_four"] == report["four_to_five"] == 0
    assert metrics(levels, results, "A")["four_to_five"] == 1
    with pytest.raises(ValueError):
        metrics(levels, results[:-1], "B")


def test_report_pairs_by_id_and_excludes_two_arm_rows():
    from classificator.loc6_grammar import compare

    refs = [
        dict(word_id="1", word="apar", human="5", cohort="100", type="N"),
        dict(word_id="2", word="iț", human="4", cohort="150", type="N"),
    ]
    results = {"2": dict(A=1, B=4), "1": dict(A=4, B=3, C=5, D=5)}
    report = compare(refs, results)
    assert report["all"]["A"]["n"] == 1
    assert report["all"]["B"]["introduced"] == 1
    assert report["AB"]["B"]["fixed"] == 1
    assert report["100"]["C"]["exact5"] == 1
    with pytest.raises(ValueError):
        compare(refs, {"3": results["1"]})
    with pytest.raises(ValueError):
        compare(refs, {"1": dict(A=4, B=4, C=4)})


def test_wrong_gender_and_conflicting_sense_are_not_propagated():
    r = dict(word="ițar", type="N", gender="M", witness_match="0")
    loc = dict(word="ițar", code="N", inflection="ițare", restriction="")
    assert prompts(r, loc, []) == {}
    with pytest.raises(ValueError):
        prompts(dict(r, witness_match="1"), loc, [])


def test_refuse_malformed_adjective_or_verb():
    with pytest.raises(ValueError):
        prompts(
            dict(word="arat", type="A", gender=""),
            dict(
                word="arat",
                code="A",
                restriction="",
                inflection="arată",
                masculine="",
                feminine="casă",
            ),
            [],
        )
    with pytest.raises(ValueError):
        prompts(
            dict(word="rugi", type="V", gender=""),
            dict(word="rugi", code="V", restriction="S", inflection=""),
            [],
        )


def test_directional_rare_errors_and_exact_paired_test():
    from classificator.loc6_grammar import metrics

    levels = [5] * 6 + [4, 4, 5]
    scores = [dict(A=1, B=5)] * 6 + [dict(A=5, B=5), dict(A=1, B=1), dict(A=4, B=4)]
    report = metrics(levels, scores, "B")
    assert report["paired_p"] == 0.03125
    assert (report["major4"], report["major5"]) == (1, 0)
    assert report["four_to_five"] == report["five_to_four"] == 1
    assert metrics(levels, scores, "A")["paired_p"] == 1


def test_sorted_frozen_probe_has_106_token_wrapper(tmp_path):
    from classificator.loc6_grammar import execute
    from tests.test_loc6_nemotron import response

    r = dict(word="abhorat", type="A", gender="")
    loc = dict(
        word="abhorat",
        code="A",
        inflection="abhorată",
        restriction="",
        masculine="masculin:",
        feminine="feminin:",
    )
    q = prompts(r, loc, [])["B"]
    q["state"]["evidence"] = dict(sorted(q["state"]["evidence"].items()))
    assert execute(tmp_path, {"1": {"B": q}}, lambda qs: [300], lambda q: response(q, 1)) == {
        "1": {"B": 5}
    }
