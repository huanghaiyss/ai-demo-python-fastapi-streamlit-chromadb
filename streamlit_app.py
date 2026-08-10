import os

import httpx
import streamlit as st


API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
TIMEOUT = httpx.Timeout(180.0, connect=10.0)

st.set_page_config(page_title="工业设备智能知识库", page_icon="🛠️", layout="wide")
st.title("🛠️ 工业设备智能知识库")
st.caption("文档入库 · 故障检索 · AI 维修建议 · 自动报告")


def api_error(response: httpx.Response) -> str:
    try:
        return str(response.json().get("detail", response.text))
    except Exception:
        return response.text


with st.sidebar:
    st.header("知识库管理")
    files = st.file_uploader(
        "上传维修文档",
        type=["md", "markdown", "pdf"],
        accept_multiple_files=True,
        help="单文件最大 30 MB",
    )
    if st.button("切片并写入知识库", type="primary", disabled=not files):
        for item in files or []:
            with st.spinner(f"正在处理 {item.name}…首次加载嵌入模型可能较慢"):
                try:
                    response = httpx.post(
                        f"{API_URL}/api/documents",
                        files={"file": (item.name, item.getvalue(), item.type)},
                        timeout=TIMEOUT,
                    )
                    if response.is_success:
                        result = response.json()
                        st.success(f"{item.name}：{result['chunk_count']} 个切片")
                    else:
                        st.error(f"{item.name}：{api_error(response)}")
                except httpx.RequestError as exc:
                    st.error(f"无法连接后端：{exc}")

    st.divider()
    try:
        health = httpx.get(f"{API_URL}/api/health", timeout=10).json()
        st.success("后端服务正常")
        st.metric("知识切片数", health["collection_count"])
        st.caption("LLM：" + ("已配置" if health["llm_configured"] else "离线检索模式"))
        documents = httpx.get(f"{API_URL}/api/documents", timeout=10).json()
        if documents:
            st.markdown("**已入库文档**")
            for document in documents:
                st.caption(f"• {document['filename']}（{document['chunk_count']} 片）")
    except Exception:
        st.error("后端未启动，请检查 FastAPI 服务")

left, right = st.columns([2, 1])
with left:
    equipment_name = st.text_input("设备名称", placeholder="例如：CNC-01 数控车床")
    fault = st.text_area(
        "故障描述",
        height=150,
        placeholder="例如：主轴运行约 20 分钟后温度报警，伴随轻微异响，停机冷却后可短暂恢复。",
    )
with right:
    st.info("请描述报警代码、发生条件、声音/温度/压力等现象。涉及带电、带压或旋转部件时，先停机并执行锁定挂牌。")
    technician = st.text_input("维修人员（报告可选）")
    top_k = st.slider("检索片段数", min_value=1, max_value=10, value=4)

if st.button("开始智能诊断", type="primary", use_container_width=True):
    if len(fault.strip()) < 3:
        st.warning("请填写更完整的故障描述。")
    else:
        with st.spinner("正在检索知识库并生成维修建议…"):
            try:
                response = httpx.post(
                    f"{API_URL}/api/query",
                    json={"fault_description": fault, "top_k": top_k},
                    timeout=TIMEOUT,
                )
                if response.is_success:
                    st.session_state["diagnosis"] = response.json()
                else:
                    st.error(api_error(response))
            except httpx.RequestError as exc:
                st.error(f"诊断请求失败：{exc}")

result = st.session_state.get("diagnosis")
if result:
    st.subheader("维修建议")
    if not result["llm_used"]:
        st.warning("当前未配置 API Key，以下为离线检索结果。")
    st.markdown(result["advice"])

    with st.expander("查看检索依据", expanded=True):
        for index, item in enumerate(result["references"], start=1):
            page = f" · 第 {item['page']} 页" if item.get("page") else ""
            st.markdown(
                f"**[{index}] {item['source']}{page} · 相关度 {item['score']:.2%}**"
            )
            st.write(item["text"])

    report_response = httpx.post(
        f"{API_URL}/api/reports",
        json={
            "equipment_name": equipment_name or "未指定设备",
            "fault_description": result["fault_description"],
            "advice": result["advice"],
            "references": result["references"],
            "technician": technician,
        },
        timeout=30,
    )
    if report_response.is_success:
        report = report_response.json()
        st.download_button(
            "下载维修报告（Markdown）",
            data=report["markdown"].encode("utf-8"),
            file_name=report["filename"],
            mime="text/markdown",
            use_container_width=True,
        )

