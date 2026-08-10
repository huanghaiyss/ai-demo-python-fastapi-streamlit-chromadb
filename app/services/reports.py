from datetime import datetime

from app.models import ReportRequest


def build_report(request: ReportRequest) -> tuple[str, str]:
    now = datetime.now()
    reference_lines = []
    for index, item in enumerate(request.references, start=1):
        location = f"第 {item.page} 页" if item.page else f"片段 {item.chunk_index}"
        reference_lines.append(
            f"{index}. **{item.source}**（{location}，相关度 {item.score:.2%}）\n\n"
            f"   > {item.text.replace(chr(10), ' ')[:500]}"
        )
    references = "\n\n".join(reference_lines) or "无"
    markdown = f"""# 工业设备维修报告

| 项目 | 内容 |
|---|---|
| 报告编号 | MR-{now:%Y%m%d-%H%M%S} |
| 设备名称 | {request.equipment_name} |
| 报告时间 | {now:%Y-%m-%d %H:%M:%S} |
| 维修人员 | {request.technician or '未填写'} |

## 一、故障描述

{request.fault_description}

## 二、AI 辅助维修建议

{request.advice}

## 三、知识库依据

{references}

## 四、现场执行记录

- 实际故障原因：
- 已执行措施：
- 更换备件：
- 测试结果：
- 恢复生产时间：

## 五、安全与审批

> 本报告由 AI 辅助生成，仅供持证维修人员参考。现场操作前必须执行停机、锁定挂牌（LOTO）和风险评估，并以设备原厂手册及企业安全规程为准。

- 维修人员签字：________________
- 审核人员签字：________________
"""
    return f"maintenance-report-{now:%Y%m%d-%H%M%S}.md", markdown

