# 架构设计

## 目标

本 Demo 面向工业维修知识问答，采用前后端分离、本地向量化、远程 LLM 推理的结构。维修资料和向量库保留在本机；仅检索命中的少量文本片段会随故障描述发送给 OpenAI 兼容接口。

## 组件

```text
浏览器
  |
  v
Streamlit 中文界面 (:8501)
  | HTTP/JSON
  v
FastAPI 服务 (:8000)
  |-- 文档解析: Markdown / pypdf
  |-- 递归式字符切片: 700 字符，120 字符重叠
  |-- E5 嵌入: intfloat/multilingual-e5-small
  |-- ChromaDB: 本地持久化、余弦检索
  |-- OpenAI 兼容客户端: DeepSeek 等
  `-- Markdown 维修报告生成器
```

## 数据流

1. 上传：界面把 PDF/Markdown 发送给 `/api/documents`。
2. 入库：后端提取文本，按页保留 PDF 页码，切片后用 `passage:` 前缀编码并写入 ChromaDB。
3. 检索：故障描述用 `query:` 前缀编码，按余弦相似度取 Top-K。
4. 生成：命中片段连同来源编号发送给 LLM，模型输出带引用的维修建议。
5. 报告：`/api/reports` 合并设备信息、故障、建议和检索依据，生成可下载 Markdown。

## 关键设计

- 相同文件内容使用 SHA-256 短哈希作为文档 ID，重复上传执行幂等更新。
- API Key 未配置时仍可完成入库和检索，界面明确显示“离线检索模式”。
- 模型按首次入库或查询懒加载，健康检查不会触发大模型加载。
- LLM 被约束为只依据检索片段回答，并附带安全边界；输出仍需持证人员复核。
- Chroma 数据和 Hugging Face 模型缓存使用 Docker volume 持久化。

