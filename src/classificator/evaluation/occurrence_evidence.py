"""Offline occurrence-to-sense candidates; never a semantic truth or rarity scorer."""

import hashlib
import json
import re
import math
from pathlib import Path

from ..models import BaseWordRow
from .dataset import relative_inputs, resolve_inputs, _read_csv, _write_csv, _sha256
from .d1_compatibility import _check_hashes, _save
from .spacy_pos import _contexts, _observation, _category
from .lexical_evidence import read_lexical_evidence
from .d1_observed_pos import _categories


def _digest(value):
    encoded = (
        value.encode()
        if isinstance(value, str)
        else json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    )
    return hashlib.sha256(encoded).hexdigest()


def _pos_match(category, label):
    normalized = _categories([label])
    if category in {"other", "unclear"}:
        return "unclear"
    if category in normalized["categories"]:
        return "match"
    if (
        normalized["uncertain"]
        or normalized["mixed"]
        or (normalized["generic_verb"] and category in {"verbal_participle", "gerund", "supine"})
    ):
        return "unclear"
    return "mismatch"


def _window(text, start, end):
    left = max([m.end() for m in re.finditer(r"[.!?;\n]", text[:start])], default=0)
    after = re.search(r"[.!?;\n]", text[end:])
    right = end + after.end() if after else len(text)
    while left < right and text[left].isspace():
        left += 1
    while right > left and text[right - 1].isspace():
        right -= 1
    return left, right


def _enough_text(text):
    return len(re.findall(r"[^\W\d_]+", text)) >= 5 and sum(c.isalpha() for c in text) >= 30


def _quality(text, start, end, window):
    flags = []
    urls = re.finditer(r"https?://\S+|www\.\S+|\b[\w-]+(?:\.[\w-]+)+\b", text)
    if any(m.start() <= start and m.end() >= end for m in urls):
        flags.append("target_in_url")
    words = re.findall(r"[^\W\d_]+", window.casefold())
    if len(words) < 3:
        flags.append("short_window")
    if any(len(set(words[i : i + 4])) == 1 for i in range(len(words) - 3)):
        flags.append("repeated_run")
    if re.search(r"<[^>]+>", window):
        flags.append("markup")
    if "\ufffd" in window or any(ord(c) < 32 and c not in "\t\r\n" for c in window):
        flags.append("damaged_characters")
    visible = [c for c in window if not c.isspace()]
    if len(visible) >= 20 and sum(c.isalpha() for c in visible) / len(visible) < 0.5:
        flags.append("low_letter_fraction")
    return sorted(flags)


def _inputs(contexts_csv, lexical_csv, baseline_csv):
    paths = [Path(p).resolve() for p in [contexts_csv, lexical_csv, baseline_csv]]
    report_path = paths[2].with_name("report.json")
    hashes = {str(p): _sha256(p) for p in [*paths, report_path]}
    report = json.loads(report_path.read_text())
    if report["schema"] != "spacy-pos-comparison-v1":
        raise ValueError("Invalid control schema")
    for path in paths[:2]:
        expected = [h for p, h in report["inputs"].items() if Path(p).name == path.name]
        if expected != [hashes[str(path)]]:
            raise ValueError("Control source changed")
    contexts = {r["context_id"]: r for r in _contexts(paths[0])}
    controls = _read_csv(
        paths[2], {"context_id", "word_id", "word", "observed_pos", "alignment", "occurrences_json"}
    )
    if len(controls) != len(contexts) or {r["context_id"] for r in controls} != set(contexts):
        raise ValueError("Context grids differ")
    for r in controls:
        ctx = contexts[r["context_id"]]
        if any(ctx[k] != r[k] for k in ["word_id", "word"]):
            raise ValueError("Context identity differs")
        tokens = json.loads(r["occurrences_json"])
        seen = set()
        for t in tokens:
            start, end = t["start"], t["end"]
            if (
                type(start) is not int
                or type(end) is not int
                or not 0 <= start < end <= len(ctx["context"])
                or ctx["context"][start:end] != r["word"]
                or t["text"] != r["word"]
                or (start, end) in seen
                or t["category"] != _category(t)
            ):
                raise ValueError("Invalid native occurrence")
            seen.add((start, end))
        projection = _observation(ctx, tokens)
        if (
            projection["prediction"] != r["observed_pos"]
            or projection["alignment"] != r["alignment"]
        ):
            raise ValueError("Native projection differs")
        if not re.search(r"(?<!\w)" + re.escape(r["word"]) + r"(?!\w)", ctx["context"]):
            raise ValueError("No exact occurrence")
    _check_hashes(hashes)
    return hashes, contexts, controls


def _language_result(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"language", "score", "runner_up", "margin"}
        or any(
            not isinstance(value[k], str) or not re.fullmatch(r"[a-z]{2,3}", value[k])
            for k in ["language", "runner_up"]
        )
        or value["language"] == value["runner_up"]
        or any(
            type(value[k]) not in {int, float} or not math.isfinite(value[k])
            for k in ["score", "margin"]
        )
        or value["margin"] < 0
    ):
        raise ValueError("Invalid language result")


class _LanguageReceipts:
    def __init__(self, out, detector):
        self.root = out / "language-records"
        self.root.mkdir(exist_ok=True)
        self.detector = detector
        if any(json.loads(p.read_text()).get("status") != "ok" for p in self.root.glob("*.json")):
            raise ValueError(
                "Previous failed/interrupted language receipt; use new output directory"
            )

    def __call__(self, text):
        digest = _digest(text)
        path = self.root / (digest + ".json")
        if path.exists():
            record = json.loads(path.read_text())
            if record["text_sha256"] != digest:
                raise ValueError("Language receipt changed")
            value = record["response"]
            _language_result(value)
            return value
        record = dict(text_sha256=digest, status="started")
        _save(path, record)
        try:
            value = self.detector(text)
            _language_result(value)
        except Exception as error:
            _save(path, dict(record, status="failed", error=type(error).__name__))
            raise
        _save(path, dict(record, status="ok", response=value))
        return value


def build_occurrence_evidence(
    contexts_csv, lexical_csv, baseline_csv, output_dir, *, detector, model
):
    hashes, contexts, controls = _inputs(contexts_csv, lexical_csv, baseline_csv)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    protocol = dict(
        schema="occurrence-evidence-v1",
        inputs=relative_inputs(out, hashes),
        model=model,
        implementation_sha256=_sha256(Path(__file__)),
    )
    if (out / "protocol.json").exists() and json.loads(
        (out / "protocol.json").read_text()
    ) != protocol:
        raise ValueError("Source/model/implementation changed")
    if (out / "manifest.json").exists():
        saved = json.loads((out / "manifest.json").read_text())
        _check_hashes({str(out / p): h for p, h in saved["artifacts"].items()})
    _save(out / "protocol.json", protocol)
    detector = _LanguageReceipts(out, detector)
    lex_rows = _read_csv(Path(lexical_csv), {"word_id", "word", "evidence_json"})
    items = [BaseWordRow(int(r["word_id"]), r["word"], "N") for r in lex_rows]
    lexical = read_lexical_evidence(Path(lexical_csv), items)
    identities = {i.word_id: i.word for i in items}
    if any(identities.get(int(r["word_id"])) != r["word"] for r in controls):
        raise ValueError("Lexical identity differs")
    rows, occurrences = [], []
    for r in controls:
        text = contexts[r["context_id"]]["context"]
        whole_language = detector(text)
        tokens = {(t["start"], t["end"]): t for t in json.loads(r["occurrences_json"])}
        spans = [m.span() for m in re.finditer(r"(?<!\w)" + re.escape(r["word"]) + r"(?!\w)", text)]
        for start, end in spans:
            token = tokens.get((start, end))
            occurrence_id = f"{r['context_id']}:{start}-{end}"
            left, right = _window(text, start, end)
            window = text[left:right]
            local_language = whole_language if window == text else detector(window)
            language_status = (
                "insufficient_text"
                if not _enough_text(window)
                else "ambiguous_model"
                if local_language["margin"] == 0
                else "ro_signal"
                if local_language["language"] == "ro"
                else "non_ro_signal"
            )
            quality = _quality(text, start, end, window)
            own = []
            for index, sense in enumerate(lexical[int(r["word_id"])]["senses"]):
                pos = _pos_match(token["category"] if token else "unclear", sense["pos"])
                number = "not_restricted"
                if sense["number_restriction"]:
                    observed = token["morph"].get("Number") if token else None
                    required = {"singular": "Sing", "plural": "Plur"}[sense["number_restriction"]]
                    number = (
                        "unclear"
                        if observed not in {"Sing", "Plur"}
                        else "match"
                        if observed == required
                        else "mismatch"
                    )
                status = (
                    "excluded"
                    if "mismatch" in {pos, number}
                    else "unclear"
                    if "unclear" in {pos, number}
                    else "candidate"
                )
                own.append(
                    dict(
                        context_id=r["context_id"],
                        occurrence_id=occurrence_id,
                        word_id=r["word_id"],
                        word=r["word"],
                        sense_index=index,
                        pos_status=pos,
                        number_status=number,
                        status=status,
                        restriction_scope="explicit_number_only",
                        semantic_status="unverified",
                        sense_sha256=_digest(sense),
                        sense_json=json.dumps(sense, ensure_ascii=False),
                    )
                )
            rows.extend(own)
            candidates = sum(link["status"] == "candidate" for link in own)
            binding = (
                "candidates_only"
                if candidates
                else "unclear"
                if any(link["status"] == "unclear" for link in own)
                else "no_local_senses"
                if not own
                else "no_structural_candidate"
            )
            occurrences.append(
                dict(
                    context_id=r["context_id"],
                    occurrence_id=occurrence_id,
                    word_id=r["word_id"],
                    word=r["word"],
                    start=start,
                    end=end,
                    context_sha256=_digest(text),
                    lexical_sha256=_digest(lexical[int(r["word_id"])]),
                    token_json=json.dumps(token, ensure_ascii=False),
                    candidate_senses=candidates,
                    binding_status=binding if token else "unaligned",
                    semantic_status="unverified",
                    window_start=left,
                    window_end=right,
                    window_sha256=_digest(window),
                    language_local_json=json.dumps(local_language),
                    language_context_json=json.dumps(whole_language),
                    language_status=language_status,
                    language_scope_disagreement=local_language["language"]
                    != whole_language["language"],
                    quality_flags_json=json.dumps(quality),
                    semantic_quality="unverified",
                    quality_status="surface_risk" if quality else "no_surface_flag",
                )
            )
    _check_hashes(hashes)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    _write_csv(
        out / "links.csv",
        list(rows[0]) if rows else ["context_id", "occurrence_id", "sense_index", "status"],
        rows,
    )
    _write_csv(out / "occurrences.csv", list(occurrences[0]), occurrences)
    artifacts = {
        str(p.relative_to(out)): _sha256(p)
        for p in [
            out / "links.csv",
            out / "occurrences.csv",
            out / "protocol.json",
            *sorted((out / "language-records").glob("*.json")),
        ]
    }
    _save(out / "manifest.json", dict(**protocol, artifacts=artifacts))
    return occurrences


def compare_occurrences_csv(package_dir, baseline_csv, output_dir):
    """Fixed abstention ablations; never promote a historical rejection/abstention."""
    from collections import Counter, defaultdict
    from tempfile import TemporaryDirectory
    from .d1_compatibility import compatibility_metrics, LABELS

    pack, base, out = map(Path, [package_dir, baseline_csv, output_dir])
    if out.exists():
        raise FileExistsError(out)
    manifest_path = pack / "manifest.json"
    hashes = {str(manifest_path.resolve()): _sha256(manifest_path)}
    manifest = json.loads(manifest_path.read_text())
    hashes.update(resolve_inputs(pack, manifest["inputs"]))
    hashes.update({str((pack / p).resolve()): h for p, h in manifest["artifacts"].items()})
    if manifest["schema"] != "occurrence-evidence-v1" or hashes.get(str(base.resolve())) != _sha256(
        base
    ):
        raise ValueError("Baseline/package changed")
    _check_hashes(hashes)
    controls = _read_csv(
        base, {"context_id", "word_id", "word", "cohort", "reference", "prediction"}
    )
    observations = _read_csv(
        pack / "occurrences.csv",
        {"context_id", "occurrence_id", "binding_status", "language_status", "quality_status"},
    )
    by_context = defaultdict(list)
    for r in observations:
        by_context[r["context_id"]].append(r)
    if len(controls) != len(by_context) or {r["context_id"] for r in controls} != set(by_context):
        raise ValueError("Context grids differ")
    rows = []
    for old in controls:
        if (
            old["cohort"] not in {"150", "50"}
            or old["reference"] not in LABELS
            or old["prediction"] not in LABELS
        ):
            raise ValueError("Invalid comparison cohort/label")
        own = by_context[old["context_id"]]
        if any(r["word_id"] != old["word_id"] or r["word"] != old["word"] for r in own):
            raise ValueError("Occurrence identity differs")
        binding = any(r["binding_status"] != "candidates_only" for r in own)
        language = any(r["language_status"] == "non_ro_signal" for r in own)
        quality = any(r["quality_status"] == "surface_risk" for r in own)
        row = {k: old[k] for k in ["context_id", "word_id", "word", "cohort", "reference"]}
        row.update(
            baseline_prediction=old["prediction"],
            binding_gap=binding,
            language_risk=language,
            quality_risk=quality,
            occurrence_count=len(own),
        )
        for name, blocked in [
            ("binding", binding),
            ("language", language),
            ("quality", quality),
            ("combined", binding or language or quality),
        ]:
            row[name + "_prediction"] = (
                "unclear" if blocked and old["prediction"] == "compatible" else old["prediction"]
            )
        rows.append(row)

    links = _read_csv(pack / "links.csv", {"context_id", "status"})

    def summary(group):
        ids = {r["context_id"] for r in group}
        own = [r for r in observations if r["context_id"] in ids]
        own_links = [r for r in links if r["context_id"] in ids]
        result = dict(
            diagnostics=dict(
                occurrences=len(own),
                sense_links=len(own_links),
                link_status=dict(Counter(r["status"] for r in own_links)),
                number_status=dict(Counter(r["number_status"] for r in own_links)),
                links_with_unchecked_grammar=sum(
                    bool(json.loads(r["sense_json"])["grammar"]) for r in own_links
                ),
                binding_status=dict(Counter(r["binding_status"] for r in own)),
                language_status=dict(Counter(r["language_status"] for r in own)),
                quality_flags=dict(
                    Counter(flag for r in own for flag in json.loads(r["quality_flags_json"]))
                ),
            )
        )
        for name in ["baseline", "binding", "language", "quality", "combined"]:
            key = name + "_prediction"
            result[name] = dict(
                metrics=compatibility_metrics([dict(r, prediction=r[key]) for r in group]),
                eligible_acceptances_lost=sum(
                    r["reference"] == "compatible"
                    and r["baseline_prediction"] == "compatible"
                    and r[key] != "compatible"
                    for r in group
                ),
                rejected_acceptances_removed=sum(
                    r["reference"] == "incompatible"
                    and r["baseline_prediction"] == "compatible"
                    and r[key] != "compatible"
                    for r in group
                ),
                unresolved_acceptances_removed=sum(
                    r["reference"] == "unclear"
                    and r["baseline_prediction"] == "compatible"
                    and r[key] != "compatible"
                    for r in group
                ),
                new_acceptances=sum(
                    r["baseline_prediction"] != "compatible" and r[key] == "compatible"
                    for r in group
                ),
            )
        return result

    report = dict(
        schema="occurrence-comparison-v1",
        inputs=hashes,
        model=manifest["model"],
        reference="existing_assistant_audit_not_independent_human_gold",
        promotion="none_development_diagnostic",
        all=summary(rows),
        cohorts={c: summary([r for r in rows if r["cohort"] == c]) for c in ["150", "50"]},
        occurrences=len(observations),
        binding_status=dict(Counter(r["binding_status"] for r in observations)),
        language_status=dict(Counter(r["language_status"] for r in observations)),
        quality_status=dict(Counter(r["quality_status"] for r in observations)),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".occurrence-compare-") as tmp:
        stage = Path(tmp) / "report"
        stage.mkdir()
        _check_hashes(hashes)
        _write_csv(stage / "comparison.csv", list(rows[0]), rows)
        _save(stage / "report.json", report)
        stage.rename(out)
    return report


class LangidDetector:
    """External local statistical classifier; raw ranking scores are not confidence."""

    def __init__(self, identifier):
        self.identifier = identifier

    def __call__(self, text):
        ranked = self.identifier.rank(text)
        return dict(
            language=ranked[0][0],
            score=float(ranked[0][1]),
            runner_up=ranked[1][0],
            margin=float(ranked[0][1] - ranked[1][1]),
        )
