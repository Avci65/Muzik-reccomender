"""The numbers printed in the report must be the numbers in the result files."""

import json
import shutil
from pathlib import Path

from scripts import compare_with_report as c


def test_every_printed_number_agrees(tmp_path: Path) -> None:
    output = tmp_path / "comparison.md"
    assert c.main(["--output", str(output)]) == 0
    checks = c.collect(c.ROOT / "docs/reports", c.find_report(), list(c.NAMES))
    # 3 x 5 cells; 3 x (6 x 4 + listeners); 3 x (5 x 4 + listeners); 12 numbers in Section VI
    assert {p: sum(x.place == p for x in checks) for p in ("Table II", "Table IV", "Table V", "Section VI")} == {
        "Table II": 15, "Table IV": 75, "Table V": 63, "Section VI": 12}
    assert output.read_text(encoding="utf-8").count("| same |") == 165


def test_a_changed_result_is_found(tmp_path: Path, capsys) -> None:
    reports = tmp_path / "reports"
    shutil.copytree(c.ROOT / "docs/reports", reports, ignore=shutil.ignore_patterns("per_run"))
    path = reports / "v11_summaries/yambda/mixed_hybrid.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["summary"]["mixed_hybrid"]["mean"]["ndcg@10"] += 0.001
    path.write_text(json.dumps(data), encoding="utf-8")
    assert c.main(["--reports-dir", str(reports)]) == 1
    assert "Mixed hybrid ndcg@10" in capsys.readouterr().out
    assert c.main(["--reports-dir", str(reports), "--tolerance", "0.002"]) == 0


def test_verdict() -> None:
    check = lambda printed, found: c.Check("", "yambda", "", printed, found).verdict(0.002)
    assert [check("0.0933", 0.09334), check("0.0933", 0.0950), check("0.0933", 0.0960), check("9,154", 9154), check("9,154", 9155)] == [
        "same", "close", "DIFFERENT", "same", "DIFFERENT"]
