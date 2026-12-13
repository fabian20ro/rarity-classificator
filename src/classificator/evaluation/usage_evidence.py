"""Score-free, local usage evidence with explicit source and context limitations."""

import json
import hashlib
import re
from collections import Counter
from urllib.parse import urlsplit
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from .corola_fallback import _evidence as read_corola
from .fineweb_fallback import _evidence as read_fineweb
from .wordfreq_baseline import _source as read_wordfreq
from .lexical_evidence import read_lexical_evidence, missing_definition_pos
from .definition_frequency import TOKEN
from .dataset import relative_inputs, _lexeme, _sha256, _vocabulary, _write_csv, _read_csv
from .judge_comparison import _indexed

POLICY = "local-usage-evidence-v1"


CONTEXT_FIELDS = [
    "context_id",
    "word_id",
    "word",
    "url",
    "crawl_year",
    "document_sha256",
    "snippet_sha256",
    "context",
    "review_decision",
    "decision",
    "reason",
    "observed_pos",
    "exclusion",
]


def _contexts(targets, lexical, fineweb, fineweb_dir, reviews_csv):
    witnesses = _read_csv(
        fineweb_dir / "concordances.csv", {"word", "url", "year", "sha256", "context"}
    )
    reviews = _read_csv(reviews_csv, {"context_id", "decision", "reason", "observed_pos"})
    by_id = {}
    for review in reviews:
        if (
            set(review) != {"context_id", "decision", "reason", "observed_pos"}
            or review["context_id"] in by_id
            or review["decision"] not in {"eligible", "rejected", "unresolved"}
            or not review["reason"].strip()
        ):
            raise ValueError("Invalid or duplicate context review")
        by_id[review["context_id"]] = review
    output = []
    seen_ids = set()
    for target in targets:
        wid = int(target["word_id"])
        form = _lexeme(target["word"])
        passages, hosts = set(), set()
        selected = 0
        for witness in witnesses:
            if witness["word"] != form:
                continue
            if set(witness) != {"word", "url", "year", "sha256", "context"} or not re.fullmatch(
                "[0-9a-f]{64}", witness["sha256"]
            ):
                raise ValueError("Invalid context provenance")
            raw = dict(word_id=target["word_id"], **witness)
            cid = hashlib.sha256(
                json.dumps(raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()
            if cid in seen_ids or cid not in by_id:
                raise ValueError("Every retained witness needs exactly one bound review")
            seen_ids.add(cid)
            review = by_id[cid]
            if fineweb[wid]["count"] == 0:
                raise ValueError("Context contradicts zero corpus count")
            decision = review["decision"]
            exclusion = ""
            parsed = urlsplit(witness["url"])
            host = parsed.hostname
            if (
                parsed.scheme not in {"http", "https"}
                or not host
                or witness["year"] not in {"2020", "2021", "2022", "2023", "2024"}
            ):
                decision, exclusion = "rejected", "invalid_source_metadata"
            elif form not in TOKEN.findall(_lexeme(witness["context"])):
                decision, exclusion = "rejected", "no_exact_token"
            if review["decision"] == "eligible" and (
                review["observed_pos"] not in lexical[wid]["valid_pos"]
                or review["observed_pos"] in missing_definition_pos(lexical[wid])
            ):
                raise ValueError("Eligible context requires supported valid POS and local sense")
            passage = " ".join(_lexeme(witness["context"]).split())
            if decision == "eligible":
                if passage in passages:
                    decision, exclusion = "rejected", "duplicate_passage"
                elif host in hosts:
                    decision, exclusion = "rejected", "duplicate_host"
                elif selected >= 3:
                    decision, exclusion = "rejected", "context_limit"
                else:
                    passages.add(passage)
                    hosts.add(host)
                    selected += 1
            output.append(
                dict(
                    context_id=cid,
                    word_id=target["word_id"],
                    word=target["word"],
                    url=witness["url"],
                    crawl_year=witness["year"],
                    document_sha256=witness["sha256"],
                    snippet_sha256=hashlib.sha256(witness["context"].encode()).hexdigest(),
                    context=witness["context"],
                    review_decision=review["decision"],
                    decision=decision,
                    reason=review["reason"],
                    observed_pos=review["observed_pos"],
                    exclusion=exclusion,
                )
            )
    if set(by_id) != seen_ids:
        raise ValueError("Orphan or stale context reviews")
    return output


def _source_files(inputs_dir, wordfreq_csv, fineweb_dir, corola_dir):
    paths = [inputs_dir / n for n in ["targets.csv", "targets.json", "lexical.csv", "reviews.csv"]]
    paths += [wordfreq_csv, wordfreq_csv.with_suffix(wordfreq_csv.suffix + ".metadata.json")]
    for directory in [fineweb_dir, corola_dir]:
        paths.append(directory / "manifest.json")
        manifest = json.loads((directory / "manifest.json").read_text())
        for name in manifest["artifacts"]:
            path = Path(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Invalid source artifact path")
            paths.append(directory / path)
    return {str(p.resolve()): _sha256(p) for p in paths}


def build_usage_evidence(
    inputs_dir, wordfreq_csv, fineweb_dir, corola_dir, output_dir, *, document_confirmation=None
):
    """Local CSV inputs + manifests + context reviews -> complete evidence, never scores."""
    inputs_dir, wordfreq_csv, fineweb_dir, corola_dir, output_dir = map(
        Path, [inputs_dir, wordfreq_csv, fineweb_dir, corola_dir, output_dir]
    )
    if output_dir.exists() or output_dir.is_symlink():
        raise FileExistsError(output_dir)
    hashes = _source_files(inputs_dir, wordfreq_csv, fineweb_dir, corola_dir)
    frozen = json.loads((inputs_dir / "targets.json").read_text())
    if (
        frozen["schema"] != 1
        or frozen["targets_sha256"] != _sha256(inputs_dir / "targets.csv")
        or frozen["lexical_sha256"] != _sha256(inputs_dir / "lexical.csv")
    ):
        raise ValueError("Target manifest mismatch")
    targets = list(_indexed(inputs_dir / "targets.csv", {"word", "cohort"}).values())
    if any(
        set(r) != {"word_id", "word", "cohort"}
        or not r["word"].strip()
        or r["cohort"] not in {"150", "50"}
        for r in targets
    ):
        raise ValueError("Only target identity/cohort permitted; scores forbidden")
    if set(frozen["cohort_sizes"]) != {"150", "50"} or any(
        type(n) is not int or n <= 0 or sum(r["cohort"] == c for r in targets) != n
        for c, n in frozen["cohort_sizes"].items()
    ):
        raise ValueError("Frozen cohort sizes mismatch")
    items = [SimpleNamespace(word_id=int(r["word_id"]), word=r["word"]) for r in targets]
    lexical = read_lexical_evidence(inputs_dir / "lexical.csv", items)
    fineweb, balanced = read_fineweb(fineweb_dir)
    corola = read_corola(corola_dir)
    frequencies, wf_source, _ = read_wordfreq(
        fineweb_dir / "vocabulary.csv", wordfreq_csv, _vocabulary(fineweb_dir / "vocabulary.csv")
    )
    fm = json.loads((fineweb_dir / "manifest.json").read_text())
    cm = json.loads((corola_dir / "manifest.json").read_text())
    if "concordances.csv" not in fm["artifacts"]:
        raise ValueError("Concordances must be bound by FineWeb manifest")
    for row in targets:
        wid = int(row["word_id"])
        if (
            wid not in fineweb
            or wid not in corola
            or any(source[wid]["word"] != row["word"] for source in [fineweb, corola])
        ):
            raise ValueError("Corpus target identity mismatch")
    contexts = _contexts(targets, lexical, fineweb, fineweb_dir, inputs_dir / "reviews.csv")
    output = []
    prompt = []
    for row in targets:
        wid = int(row["word_id"])
        f, c = fineweb[wid], corola[wid]
        frequency = frequencies.get(_lexeme(row["word"]))
        matching = [c for c in contexts if c["word_id"] == row["word_id"]]
        eligible = [c for c in matching if c["decision"] == "eligible"]
        output.append(
            dict(
                row,
                valid_pos=json.dumps(lexical[wid]["valid_pos"], ensure_ascii=False),
                wordfreq_frequency=frequency,
                wordfreq_status="observed" if frequency is not None else "censored",
                fineweb_count=f["count"],
                fineweb_document_count=f["document_count"],
                fineweb_host_count=f["host_count"],
                fineweb_token_total=f["token_total"],
                fineweb_frequency=f["frequency"],
                fineweb_status=f["status"],
                corola_count=c["count"],
                corola_token_total=c["token_total"],
                corola_frequency=c["frequency"],
                corola_status=c["status"],
                corola_document_count=None,
                corola_context_status="not_available",
                fineweb_retained_contexts=len(matching),
                fineweb_eligible_contexts=len(eligible),
                fineweb_context_status="eligible_available"
                if eligible
                else ("no_eligible_retained" if matching else "none_retained"),
            )
        )
        prompt.append(
            dict(
                word_id=row["word_id"],
                word=row["word"],
                valid_pos=lexical[wid]["valid_pos"],
                lexical=lexical[wid],
                wordfreq=dict(frequency=frequency, status=output[-1]["wordfreq_status"]),
                fineweb=dict(
                    count=f["count"],
                    document_count=f["document_count"],
                    host_count=f["host_count"],
                    token_total=f["token_total"],
                    frequency=f["frequency"],
                    status=f["status"],
                ),
                corola=dict(
                    count=c["count"],
                    token_total=c["token_total"],
                    frequency=c["frequency"],
                    status=c["status"],
                    document_count=None,
                    context_status="not_available",
                ),
                contexts=[
                    dict(
                        source="fineweb",
                        context_id=c["context_id"],
                        text=c["context"],
                        url=c["url"],
                        crawl_year=int(c["crawl_year"]),
                        document_sha256=c["document_sha256"],
                        snippet_sha256=c["snippet_sha256"],
                        observed_pos=c["observed_pos"],
                    )
                    for c in eligible
                ],
                limitations=[
                    "Counts pool all surface uses, not validated senses/POS.",
                    "Absence is not evidence of rarity level5.",
                    "Context eligibility is an offline audit judgment, not verified ground truth.",
                    "Sources may overlap; separate denominators; crawl year is not publication year.",
                ],
            )
        )
    coverage = dict(
        policy=POLICY,
        cohorts={},
        context_decisions={
            k: sum(c["decision"] == k for c in contexts)
            for k in ["eligible", "rejected", "unresolved"]
        },
        review_decisions=dict(Counter(c["review_decision"] for c in contexts)),
        automatic_exclusions=dict(Counter(c["exclusion"] for c in contexts if c["exclusion"])),
    )
    for cohort in ["150", "50", "all"]:
        group = [r for r in output if cohort == "all" or r["cohort"] == cohort]
        coverage["cohorts"][cohort] = dict(
            n=len(group),
            wordfreq_observed=sum(r["wordfreq_status"] == "observed" for r in group),
            fineweb_observed=sum(r["fineweb_count"] > 0 for r in group),
            corola_observed=sum(r["corola_count"] > 0 for r in group),
            any_frequency=sum(
                r["wordfreq_frequency"] is not None
                or r["fineweb_count"] > 0
                or r["corola_count"] > 0
                for r in group
            ),
            with_retained_context=sum(r["fineweb_retained_contexts"] > 0 for r in group),
            with_eligible_context=sum(r["fineweb_eligible_contexts"] > 0 for r in group),
            retained_contexts=sum(r["fineweb_retained_contexts"] for r in group),
            eligible_contexts=sum(r["fineweb_eligible_contexts"] for r in group),
        )
    provenance = dict(
        policy=POLICY,
        wordfreq=wf_source,
        fineweb=dict(
            revision=fm["protocol"]["revision"],
            primary_years=fm["protocol"]["primary_years"],
            balanced_sample=balanced,
            context_policy="first two normalized snippets retained; document sha is not snippet sha",
            counts=fm.get("counts", {}),
        ),
        corola=dict(
            source=cm["source"],
            denominator=cm.get("denominator", "sum of published filtered word-list counts"),
            contexts="not_available",
        ),
        use="local noncommercial research; no redistribution or production promotion",
        implementation={p.name: _sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
    )
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent, prefix=".usage-evidence-") as temporary:
        staged = Path(temporary) / "output"
        staged.mkdir()
        context_csv = staged / "contexts.csv"
        _write_csv(context_csv, CONTEXT_FIELDS, contexts)
        if document_confirmation is not None:
            from .optional_document_evidence import annotate

            saved, pos_csv = map(Path, document_confirmation)
            hashes.update(
                annotate(saved, pos_csv, context_csv, contexts, output, coverage, lexical)
            )
            fields = CONTEXT_FIELDS + [
                "document_witnesses_json",
                "d1_confirmation",
                "luna_confirmation",
            ]
            _write_csv(context_csv, fields, contexts)
        _write_csv(staged / "evidence.csv", list(output[0]), output)
        (staged / "prompt-evidence.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in prompt)
        )
        provenance["inputs"] = relative_inputs(output_dir, hashes)
        for name, value in [("coverage.json", coverage), ("source-provenance.json", provenance)]:
            (staged / name).write_text(
                json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
            )
        if any(_sha256(Path(p)) != digest for p, digest in hashes.items()):
            raise ValueError("Sources changed during export")
        (staged / "manifest.json").write_text(
            json.dumps(
                dict(
                    policy=POLICY,
                    inputs=provenance["inputs"],
                    artifacts={p.name: _sha256(p) for p in staged.iterdir()},
                ),
                indent=2,
            )
            + "\n"
        )
        staged.rename(output_dir)
    return coverage
