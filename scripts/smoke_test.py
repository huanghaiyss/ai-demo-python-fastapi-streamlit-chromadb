"""不调用付费 LLM 的端到端冒烟测试。"""

import os
import sys
import tempfile
import gc
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="industrial-kb-smoke-") as temp_dir:
        os.environ["CHROMA_PATH"] = str(Path(temp_dir) / "chroma")

        from app.core.config import get_settings
        from app.models import ReportRequest
        from app.services.documents import parse_document
        from app.services.knowledge_base import KnowledgeBase
        from app.services.llm import LLMService
        from app.services.reports import build_report

        settings = get_settings()
        kb = KnowledgeBase(settings)
        example_dir = PROJECT_DIR / "examples"
        uploaded = []
        for path in sorted(example_dir.iterdir()):
            if path.suffix.lower() not in {".md", ".pdf"}:
                continue
            content = path.read_bytes()
            uploaded.append(
                kb.add_document(path.name, content, parse_document(path.name, content))
            )

        query = "主轴运行二十分钟后温度报警，并出现轻微异响"
        references = kb.search(query, top_k=4)
        advice, llm_used = LLMService(settings).generate_advice(query, references)
        _, report = build_report(
            ReportRequest(
                equipment_name="CNC-01",
                fault_description=query,
                advice=advice,
                references=references,
            )
        )

        assert len(uploaded) == 2
        assert kb.collection.count() >= 2
        assert references
        assert "CNC" in references[0].source
        assert not llm_used
        assert "工业设备维修报告" in report
        print(
            f"SMOKE_OK documents={len(uploaded)} chunks={kb.collection.count()} "
            f"top_source={references[0].source} top_score={references[0].score}"
        )
        kb.client._system.stop()
        del kb
        gc.collect()


if __name__ == "__main__":
    main()
