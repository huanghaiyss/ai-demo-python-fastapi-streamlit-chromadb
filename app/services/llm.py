from openai import OpenAI

from app.core.config import Settings
from app.models import RetrievedChunk


SYSTEM_PROMPT = """你是一名谨慎的工业设备维修工程师。请仅依据给定的知识库片段回答。
输出中文维修建议，结构必须包含：故障判断、可能原因、安全措施、排查步骤、维修措施、验证方法。
不要虚构零件参数或手册内容。不确定时明确说明，并建议停机、隔离能源或联系厂家。
在采用知识片段时用 [1]、[2] 标注来源。"""


class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return bool(self.settings.openai_api_key.strip())

    def generate_advice(self, fault: str, chunks: list[RetrievedChunk]) -> tuple[str, bool]:
        if not chunks:
            return (
                "知识库中没有可用内容。请先上传设备维修文档，再提交故障描述。",
                False,
            )
        context = "\n\n".join(
            f"[{index}] 来源：{chunk.source}"
            f"{f'，第{chunk.page}页' if chunk.page else ''}\n{chunk.text}"
            for index, chunk in enumerate(chunks, start=1)
        )
        if not self.configured:
            return self._fallback(fault, chunks), False

        client = OpenAI(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_base_url,
        )
        response = client.chat.completions.create(
            model=self.settings.llm_model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"故障描述：\n{fault}\n\n知识库片段：\n{context}",
                },
            ],
        )
        return response.choices[0].message.content or "模型未返回内容", True

    @staticmethod
    def _fallback(fault: str, chunks: list[RetrievedChunk]) -> str:
        sources = "\n".join(
            f"- [{index}] {chunk.source}：{chunk.text[:180]}"
            for index, chunk in enumerate(chunks, start=1)
        )
        return f"""### 离线检索结果

当前未配置 LLM API Key，已完成向量检索，但未调用大模型生成诊断。

**故障描述**：{fault}

**相关维修知识**：
{sources}

请配置 `OPENAI_API_KEY` 后重新诊断。涉及带电、带压、旋转或高温设备时，应先停机并执行能源隔离。"""

