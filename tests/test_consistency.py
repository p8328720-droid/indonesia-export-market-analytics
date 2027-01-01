"""Tests for sensitivity scenarios."""

from pathlib import Path

from src.analysis.consistency import run_scenarios


def test_sensitivity_scenarios_produce_all_cases(tmp_path: Path) -> None:
    comparison, summary = run_scenarios()

    assert set(summary["scenario"]) == {
        "baseline",
        "tahun_terakhir_hilang",
        "satu_nilai_naik_100_persen",
        "indikator_dihapus",
    }
    assert len(comparison) == 40
