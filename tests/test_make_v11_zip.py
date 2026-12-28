import json
from pathlib import Path

import pytest

from scripts import make_v11_zip as z


def test_runs_have_config_metrics_log_and_note(tmp_path: Path) -> None:
    names = z.build_runs(tmp_path)
    assert len(names) == len(set(names)) == 9
    for name in names:
        assert name[:10].isdigit()
        for file in ("config.yaml", "metrics.json", "run.log", "note.md"):
            assert (tmp_path / name / file).stat().st_size > 0
    five = next(n for n in names if n.endswith("lfm-beyms-five-seed"))
    source = z.ROOT / "docs/reports/t011_summaries/lfm_beyms/summary_mean_std.json"
    assert json.loads((tmp_path / five / "metrics.json").read_text(encoding="utf-8")) == json.loads(source.read_text(encoding="utf-8"))


def test_code_readme_is_english_and_links_out_of_code() -> None:
    text = z.code_readme()
    assert "](../cards/dataset_card.md)" in text and "](../demo/README.md)" in text
    assert "Haberleşme" not in text


@pytest.mark.parametrize("name,text", [("a.csv", "x"), ("a.md", "C:\\Users\\someone\\x"), ("a.md", "mail someone@site.com")])
def test_check_finds_raw_data_and_private_details(tmp_path: Path, name: str, text: str) -> None:
    (tmp_path / name).write_text(text, encoding="utf-8")
    assert len(z.check(tmp_path)) == 1


def test_references_match_the_report() -> None:
    import re
    tex = (z.ROOT / "report/v11_IEEE_REPORT.tex").read_text(encoding="utf-8")
    bib = (z.ROOT / "report/references.bib").read_text(encoding="utf-8")
    assert re.findall(r"\\bibitem\{(\w+)\}", tex) == re.findall(r"@\w+\{(\w+),", bib)
    assert re.findall(r"doi: (\S+)\.\n", tex) == re.findall(r"doi = \{([^}]+)\}", bib)


@pytest.mark.parametrize("name,text", [("playlist_data.js", ""), ("other.js", "window.DEMO_DATA.users.someone = {};")])
def test_check_finds_personal_profiles(tmp_path: Path, name: str, text: str) -> None:
    (tmp_path / name).write_text(text, encoding="utf-8")
    assert z.check(tmp_path) == [f"{name}: profile of a real person"]
    assert "demo/playlist_data.js" not in z.tracked("demo")
