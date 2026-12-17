"""Audit exact headwords independently of the page's lookup key."""

from pathlib import Path
import runpy

import pytest

from tests.test_local_evidence import body, heading, meaning

audit = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "docs/research/2026-12-18-lexical-audit/audit.py")
)


def article(word, pos, ident, source=True):
    badge = '<span class="badge-source" title="DEX">DEX</span>' if source else ""
    return heading(word, pos) + body(meaning(ident, "Text.").replace("</div>", badge + "</div>"))


def test_same_page_different_diacritics_and_pos_do_not_transfer():
    html = article("masa", "verb", 1) + article("masă", "substantiv feminin", 2)
    assert set(audit["headings"](html)) == {"masa", "masă"}
    rows = list(audit["witnesses"](html, "masă", {"N"}))
    assert [(r["sense_id"], r["status"], r["dictionaries"]) for r in rows] == [
        ("meaning2", "supported", '["DEX"]')
    ]
    assert list(audit["witnesses"](html, "masa", {"N"}))[0]["status"] == "wrong_pos"


@pytest.mark.parametrize(
    "html",
    [article("masă", "substantiv feminin", 2, False), article("masă", "substantiv feminin", 2) * 2],
)
def test_unattributed_or_ambiguous_source_is_excluded(html):
    rows = list(audit["witnesses"](html, "masă", {"N"}))
    assert rows and all(r["status"] == "missing_source" for r in rows)


def test_reject_modified_page(tmp_path):
    cache = tmp_path / ".cache/dex_definitions"
    cache.mkdir(parents=True)
    (cache / "A.json").write_text("{}")
    source = tmp_path / "local-source-audit-2026-10-24"
    source.mkdir()
    (source / "cache-ledger.csv").write_text("file,sha256\nA.json,invalid\n")
    with pytest.raises(ValueError, match="hash mismatch"):
        next(audit["pages"](tmp_path, tmp_path))
