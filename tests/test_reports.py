from app.models import ReportRequest, RetrievedChunk
from app.services.reports import build_report


def test_report_contains_fields_and_source():
    request = ReportRequest(
        equipment_name="空压机 A-01",
        fault_description="排气温度过高",
        advice="检查冷却系统 [1]",
        technician="张工",
        references=[
            RetrievedChunk(
                text="清洁冷却器。",
                source="空压机手册.pdf",
                page=3,
                chunk_index=2,
                score=0.88,
            )
        ],
    )
    filename, report = build_report(request)
    assert filename.endswith(".md")
    assert "空压机 A-01" in report
    assert "张工" in report
    assert "空压机手册.pdf" in report

