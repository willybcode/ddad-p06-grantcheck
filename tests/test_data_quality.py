from __future__ import annotations

from src.data_quality import write_data_quality_report


def test_data_quality_report(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "participants.csv").write_text(
        "ParticipantID,ParticipantAlias,Department,Role,MobilityBudgetHUF\n"
        "MP01,Alice,Informatics,Staff,900000\n",
        encoding="utf-8",
    )
    (data / "categories.csv").write_text(
        "CategoryCode,CategoryName,CapHUF\nTRAVEL,Travel,180000\n",
        encoding="utf-8",
    )
    (data / "claims_team.csv").write_text(
        "ClaimID,ParticipantID,CategoryCode,ExpenseDate,SubmittedDate,Amount,Currency,ClaimNote\n"
        "CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,523.56,CHF,Flight\n"
        "CL-2,MP01,TRAVEL,2026-06-30,2026-07-16,10,EUR,ok\n"
        ",MP01,TRAVEL,2026-06-30,2026-07-16,10,EUR,missing id\n",
        encoding="utf-8",
    )
    out = tmp_path / "output"
    path = write_data_quality_report(scope="team", data_dir=data, output_dir=out)
    assert path == out / "data_quality.html"
    text = path.read_text(encoding="utf-8")
    assert "P06 GrantCheck" in text
    assert "Column profile" in text
    assert "Rejected rows by reason code" in text
    assert "data:image/png;base64" in text
    assert "MISSING_ID" in text
    assert "<li>" in text
