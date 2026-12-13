"""Local sources and explicit context audit -> complete score-free CSV pack."""

import csv
import hashlib
import json

import pytest

from classificator.evaluation.usage_evidence import build_usage_evidence


def write(path, rows, fields=None):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def setup(root):
    inputs = root / "inputs"
    inputs.mkdir()
    targets = [
        dict(word_id="1", word="ata", cohort="150"),
        dict(word_id="2", word="ață", cohort="50"),
    ]
    write(inputs / "targets.csv", targets)
    write(
        inputs / "lexical.csv",
        [
            dict(
                word_id=r["word_id"],
                word=r["word"],
                evidence_json=json.dumps(
                    dict(
                        coverage="source_bounded_not_exhaustive",
                        valid_pos=["substantiv feminin"],
                        senses=[],
                        missing_definition_pos=["substantiv feminin"],
                    )
                ),
            )
            for r in targets
        ],
    )
    (inputs / "targets.json").write_text(
        json.dumps(
            dict(
                schema=1,
                cohort_sizes={"150": 1, "50": 1},
                targets_sha256=sha(inputs / "targets.csv"),
                lexical_sha256=sha(inputs / "lexical.csv"),
            )
        )
    )
    for corpus in ["fineweb", "corola"]:
        folder = root / corpus
        folder.mkdir()
        vocab = [dict(word_id=r["word_id"], word=r["word"], type="N") for r in targets]
        write(folder / "vocabulary.csv", vocab)
        rows = []
        for i, r in enumerate(vocab):
            count = 0 if i == 0 else 5
            row = dict(
                r,
                count=count,
                token_total=1000,
                frequency=count / 1000,
                status="observed" if count else "unobserved",
            )
            if corpus == "fineweb":
                row.update(document_count=count, host_count=count)
            rows.append(row)
        write(folder / "frequencies.csv", rows)
        m = dict(
            schema=1,
            policy=corpus + "-exact-forms-v1",
            vocabulary_sha256=sha(folder / "vocabulary.csv"),
            artifacts={name: sha(folder / name) for name in ["vocabulary.csv", "frequencies.csv"]},
        )
        if corpus == "fineweb":
            write(folder / "concordances.csv", [], ["word", "url", "year", "sha256", "context"])
            m.update(
                protocol=dict(
                    revision="af9c13333eb981300149d5ca60a8e9d659b276b9",
                    primary_years=[2020, 2021, 2022, 2023, 2024],
                    support=dict(count=5, documents=3, hosts=2),
                ),
                counts=dict(balanced_sample=True),
            )
            m["artifacts"]["concordances.csv"] = sha(folder / "concordances.csv")
        else:
            m.update(
                token_total=1000,
                source=dict(
                    record="7091535",
                    member="corola_word_freq_all_lowercase.tsv",
                    license="cc-by-nc-nd-4.0",
                    archive_md5="0034d61d1825b38386dfa0bc2606a314",
                    source_sha256="a" * 64,
                ),
            )
        (folder / "manifest.json").write_text(json.dumps(m))
    wf = root / "wordfreq.csv"
    write(wf, [dict(word="ață", frequency=0.0001)])
    wf.with_suffix(".csv.metadata.json").write_text(
        json.dumps(
            dict(
                schema_version=1,
                package="wordfreq",
                package_version="3.1.1",
                language="ro",
                wordlist="best",
                lookup_policy="exact-nfc-cedilla-casefold-v1",
                corpus_sha256="b" * 64,
                frequencies_sha256=sha(wf),
                vocabulary_sha256=sha(root / "fineweb/vocabulary.csv"),
                inventory_count=2,
                exported_count=1,
            )
        )
    )
    write(inputs / "reviews.csv", [], ["context_id", "decision", "reason", "observed_pos"])
    return inputs, wf, root / "fineweb", root / "corola"


def test_complete_pack_preserves_exact_forms_and_distinguishes_missing_evidence(tmp_path):
    args = setup(tmp_path)
    build_usage_evidence(*args, tmp_path / "out")
    rows = read(tmp_path / "out/evidence.csv")
    assert [r["word"] for r in rows] == ["ata", "ață"]
    assert rows[0]["wordfreq_status"] == "censored"
    assert rows[0]["wordfreq_frequency"] == ""
    assert rows[0]["fineweb_count"] == "0"
    assert rows[0]["fineweb_status"] == "unobserved"
    assert rows[1]["fineweb_count"] == "5"
    assert rows[1]["wordfreq_frequency"] == "0.0001"
    assert all(
        r["corola_context_status"] == "not_available" and r["corola_document_count"] == ""
        for r in rows
    )
    assert not any("level" in key or "prediction" in key or "score" in key for key in rows[0])


def add_contexts(args, rows, decisions):
    inputs, _, fineweb, _ = args
    write(fineweb / "concordances.csv", rows)
    f = read(fineweb / "frequencies.csv")
    for r in f:
        if any(c["word"] == r["word"] for c in rows):
            r.update(
                count="5", document_count="5", host_count="5", frequency=".005", status="observed"
            )
    write(fineweb / "frequencies.csv", f)
    m = json.loads((fineweb / "manifest.json").read_text())
    for name in ["concordances.csv", "frequencies.csv"]:
        m["artifacts"][name] = sha(fineweb / name)
    (fineweb / "manifest.json").write_text(json.dumps(m))
    lex = read(inputs / "lexical.csv")
    for r in lex:
        e = json.loads(r["evidence_json"])
        e["senses"] = [
            dict(
                pos="substantiv feminin",
                definition="Carte de joc cu putere superioară."
                if r["word"] == "ata"
                else "Fir pentru cusut.",
                number_restriction="",
                grammar=[],
                context=[],
                context_incomplete=False,
            )
        ]
        e["missing_definition_pos"] = []
        r["evidence_json"] = json.dumps(e)
    write(inputs / "lexical.csv", lex)
    manifest = json.loads((inputs / "targets.json").read_text())
    manifest["lexical_sha256"] = sha(inputs / "lexical.csv")
    (inputs / "targets.json").write_text(json.dumps(manifest))
    audit = []
    for c, (decision, reason) in zip(rows, decisions):
        raw = dict(word_id="1" if c["word"] == "ata" else "2", **c)
        cid = hashlib.sha256(
            json.dumps(raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        ).hexdigest()
        audit.append(
            dict(
                context_id=cid,
                decision=decision,
                reason=reason,
                observed_pos="substantiv feminin" if decision == "eligible" else "",
            )
        )
    write(inputs / "reviews.csv", audit)


def test_only_reviewed_exact_sense_contexts_reach_prompt_with_duplicate_audit(tmp_path):
    args = setup(tmp_path)
    contexts = [
        dict(
            word="ata",
            url="https://dentist.ro/a",
            year="2023",
            sha256="a" * 64,
            context="Folosiți ata dentară după periaj.",
        ),
        dict(
            word="ață",
            url="https://example.ro/a",
            year="2022",
            sha256="b" * 64,
            context="Coase nasturele cu ață albă.",
        ),
        dict(
            word="ață",
            url="https://other.ro/b",
            year="2024",
            sha256="c" * 64,
            context="Coase nasturele cu ață albă.",
        ),
    ]
    add_contexts(
        args,
        contexts,
        [
            ("rejected", "Sensul ață dentară nu este ata/atu."),
            ("eligible", "Fir pentru cusut, POS admis."),
            ("eligible", "Fir pentru cusut, POS admis."),
        ],
    )
    coverage = build_usage_evidence(*args, tmp_path / "out")
    audited = read(tmp_path / "out/contexts.csv")
    assert [r["decision"] for r in audited] == ["rejected", "eligible", "rejected"]
    assert audited[-1]["exclusion"] == "duplicate_passage"
    assert audited[1]["document_sha256"] == "b" * 64
    assert (
        audited[1]["snippet_sha256"] == hashlib.sha256(contexts[1]["context"].encode()).hexdigest()
    )
    payload = [
        json.loads(line)
        for line in (tmp_path / "out/prompt-evidence.jsonl").read_text().splitlines()
    ]
    assert payload[0]["contexts"] == []
    assert [c["text"] for c in payload[1]["contexts"]] == ["Coase nasturele cu ață albă."]
    assert coverage["cohorts"]["50"]["with_eligible_context"] == 1
    assert coverage["context_decisions"] == dict(eligible=1, rejected=2, unresolved=0)


@pytest.mark.parametrize(
    "defect",
    ["hash", "count", "denominator", "identity", "target_score", "review_missing", "review_pos"],
)
def test_invalid_source_or_incomplete_audit_fails_before_publication(tmp_path, defect):
    args = setup(tmp_path)
    inputs, wf, fineweb, corola = args
    if defect.startswith("review"):
        rows = [
            dict(
                word="ață",
                url="https://example.ro/a",
                year="2022",
                sha256="b" * 64,
                context="Un fir de ață albă.",
            )
        ]
        add_contexts(args, rows, [("eligible", "Fir pentru cusut.")])
        reviews = read(inputs / "reviews.csv")
        if defect == "review_missing":
            write(inputs / "reviews.csv", [], list(reviews[0]))
        else:
            reviews[0]["observed_pos"] = "verb"
            write(inputs / "reviews.csv", reviews)
    elif defect == "hash":
        with wf.open("a") as f:
            f.write("ata,0.1\n")
    elif defect == "target_score":
        rows = read(inputs / "targets.csv")
        write(inputs / "targets.csv", [dict(r, human_level=5) for r in rows])
        m = json.loads((inputs / "targets.json").read_text())
        m["targets_sha256"] = sha(inputs / "targets.csv")
        (inputs / "targets.json").write_text(json.dumps(m))
    else:
        rows = read(corola / "frequencies.csv")
        rows[0][{"count": "count", "denominator": "token_total", "identity": "word"}[defect]] = {
            "count": "-1",
            "denominator": "1001",
            "identity": "altă",
        }[defect]
        write(corola / "frequencies.csv", rows)
        m = json.loads((corola / "manifest.json").read_text())
        m["artifacts"]["frequencies.csv"] = sha(corola / "frequencies.csv")
        (corola / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(ValueError):
        build_usage_evidence(*args, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_substring_not_token_and_unresolved_never_become_model_contexts(tmp_path):
    args = setup(tmp_path)
    rows = [
        dict(
            word="ata",
            url="https://example.ro/a",
            year="2021",
            sha256="a" * 64,
            context="Acest atac este descris aici.",
        ),
        dict(
            word="ață",
            url="https://example.ro/b",
            year="2021",
            sha256="b" * 64,
            context="ață într-un fragment prea scurt",
        ),
    ]
    add_contexts(args, rows, [("eligible", "Audit test."), ("unresolved", "Sens neclar.")])
    build_usage_evidence(*args, tmp_path / "out")
    contexts = read(tmp_path / "out/contexts.csv")
    assert contexts[0]["exclusion"] == "no_exact_token"
    assert contexts[1]["decision"] == "unresolved"
    assert all(
        not json.loads(line)["contexts"]
        for line in (tmp_path / "out/prompt-evidence.jsonl").read_text().splitlines()
    )
    assert (
        read(tmp_path / "out/evidence.csv")[0]["fineweb_count"] == "5"
    )  # Never rewrite raw counts from snippets.


def test_unavailable_local_definition_cannot_be_overridden_by_eligible_review(tmp_path):
    args = setup(tmp_path)
    c = dict(
        word="ață",
        url="https://example.ro/a",
        year="2021",
        sha256="a" * 64,
        context="Fir de ață albă.",
    )
    add_contexts(args, [c], [("eligible", "Fir pentru cusut.")])
    inputs = args[0]
    lex = read(inputs / "lexical.csv")
    e = json.loads(lex[1]["evidence_json"])
    e.update(senses=[], missing_definition_pos=["substantiv feminin"])
    lex[1]["evidence_json"] = json.dumps(e)
    write(inputs / "lexical.csv", lex)
    m = json.loads((inputs / "targets.json").read_text())
    m["lexical_sha256"] = sha(inputs / "lexical.csv")
    (inputs / "targets.json").write_text(json.dumps(m))
    with pytest.raises(ValueError, match="local sense"):
        build_usage_evidence(*args, tmp_path / "out")


def test_repeat_host_is_not_independent_context_and_sources_remain_immutable(tmp_path):
    args = setup(tmp_path)
    c = dict(word="ață", year="2021", sha256="a" * 64)
    add_contexts(
        args,
        [
            dict(c, url="https://example.ro/a", context="Firul de ață este alb."),
            dict(c, url="https://example.ro/b", context="Coasem cu ață roșie."),
        ],
        [("eligible", "Fir pentru cusut.")] * 2,
    )
    before = {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    build_usage_evidence(*args, tmp_path / "out")
    assert read(tmp_path / "out/contexts.csv")[1]["exclusion"] == "duplicate_host"
    for name, digest in json.loads((tmp_path / "out/manifest.json").read_text())[
        "artifacts"
    ].items():
        assert sha(tmp_path / "out" / name) == digest
    with pytest.raises(FileExistsError):
        build_usage_evidence(*args, tmp_path / "out")
    assert all(__import__("pathlib").Path(p).read_bytes() == value for p, value in before.items())
    build_usage_evidence(*args, tmp_path / "replay")
    for name in ["evidence.csv", "contexts.csv", "prompt-evidence.jsonl", "coverage.json"]:
        assert (tmp_path / "out" / name).read_bytes() == (tmp_path / "replay" / name).read_bytes()


def test_model_packet_preserves_valid_senses_and_explicit_definition_gaps(tmp_path):
    args = setup(tmp_path)
    build_usage_evidence(*args, tmp_path / "out")
    source = {
        row["word_id"]: json.loads(row["evidence_json"]) for row in read(args[0] / "lexical.csv")
    }
    packets = [
        json.loads(line)
        for line in (tmp_path / "out/prompt-evidence.jsonl").read_text().splitlines()
    ]
    for packet in packets:
        assert packet["lexical"] == source[packet["word_id"]]
