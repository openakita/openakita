# Health Vietnam MCP Server

通过 Health Vietnam MCP 检索双语循证医学科普文章、ICD-10 疾病/WHO ATC 药物/疫苗词条、
41 项医学计算器（含 16 项 WHO 亚太标准计算器）、84,000+ 越南医疗机构目录及医疗招聘/薪酬工具，
无需 API Key，默认不会自动连接。

## 安装要求

安装 OpenAkita 后，确保使用 MCP 1.x SDK（当前 OpenAkita 客户端使用该版本的传输 API，
仓库锁定版本为 1.27.2）：

```bash
pip install 'mcp>=1.27.2,<2'
```

## 使用

1. 确保 MCP 已启用（`MCP_ENABLED=true`）。
2. 使用 `connect_mcp_server("health-vietnam")` 连接并发现 12 个只读工具及其参数 schema。
3. 使用 `call_mcp_tool(server, tool_name, arguments)` 调用工具。

常用示例：

- 推荐循证医学计算器：

```json
{
  "server": "health-vietnam",
  "tool_name": "recommend_clinical_tools",
  "arguments": {
    "query": "BMI and eGFR kidney function",
    "lang": "en",
    "limit": 5
  }
}
```

- 执行无状态临床公式计算：

```json
{
  "server": "health-vietnam",
  "tool_name": "calculate_health_metric",
  "arguments": {
    "tool": "bmi",
    "inputs": {
      "weight_kg": 68,
      "height_cm": 170
    },
    "lang": "en"
  }
}
```

- 检索医学科普指南或 ICD-10 / WHO ATC 词条：

```json
{
  "server": "health-vietnam",
  "tool_name": "search_medical_guides",
  "arguments": {
    "query": "dengue fever warning signs",
    "lang": "en",
    "limit": 5
  }
}
```

主要只读工具（`readOnlyHint: true`，共 12 项）：`search_medical_guides`、
`get_medical_knowledge_graph`、`search_medical_hubs`、`list_health_topics`、
`recommend_clinical_tools`、`calculate_health_metric`、`get_clinical_methodology`、
`get_health_quiz_methodology`、`calculate_vn_salary_benefits`、
`search_medical_directory`、`search_healthcare_jobs`、`get_career_knowledge_graph`。

工具及参数以连接后发现的 schema 为准。可使用 `get_mcp_instructions("health-vietnam")`
查看本说明，使用 `disconnect_mcp_server("health-vietnam")` 断开连接。

## 注意事项

- 匿名端点为 `https://healthvietnam.com/mcp`（Streamable HTTP，无需 API Key 或 Token）。
- 内容与计算结果仅供参考，不能替代执业医师的面对面临床诊疗。
- 本配置只提供可选 MCP 工具，默认不启用自动连接。

更多文档与可安装的 Agent Skills：[Health Vietnam GitHub](https://github.com/healthvietnam/healthvietnam.com)。
