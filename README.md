# ApprovalAI

ApprovalAI 是一个面向企业内部的制度问答与智能审批 Agent 系统。它把员工的自然语言请求转换为一套有制度依据、具备权限校验、可动态路由、可模拟提交且可审计的审批流程。

普通 LLM 只能给建议，而 ApprovalAI 能基于企业制度、员工画像和审批规则完成“判断 + 路由 + 提交 + 审计”的完整业务闭环。

## 目标用户

- 需要频繁查询制度和发起审批的企业员工
- 承担重复答疑与流程支持的 HR、财务和行政团队
- 需要控制权限、额度和合规风险的部门负责人
- 需要查看判断依据和审计轨迹的内控与管理人员

## 解决的企业痛点

- 公司制度是私有数据，通用 LLM 默认不知道，也无法可靠引用内部条款。
- 审批依赖员工权限、额度、材料和组织关系，不是简单的问答任务。
- HR、财务和行政团队需要反复回答相似问题，并人工检查材料。
- 错误审批和违规报销会带来合规风险和额外流转成本。
- ApprovalAI 为每一步保留制度依据、规则判断、路由路径和提交状态，适合企业审计场景。

## 核心能力

- 识别差旅报销、请假、采购申请、远程办公、招待报销等意图。
- 使用 LLM 进行结构化提取，并在无 API Key 时自动使用规则与正则兜底。
- 从 `knowledge/` 中检索企业私有制度，返回条款、摘要和来源。
- 并行核验制度、员工画像和材料完整性。
- 使用确定性规则判断合规性、风险等级与是否需要人工复核。
- 动态进入澄清、驳回或审批路径。
- 生成审批链、Mock 审批单和完整审计日志。
- Streamlit 界面逐步展示 Agent 执行过程与八类业务结果。

## 多 Agent 协同设计

工作流不是简单的线性调用。Intent Agent 完成结构化解析后，LangGraph 在同一计算阶段扇出三个并行节点：

- Policy Agent：检索本地企业制度。
- Employee Agent：核验员工权限、额度和组织关系。
- Material Agent：判断材料要求和缺失项。

三路结果汇合到 Validation Agent。`execution_trace` 使用 LangGraph reducer 合并，三个并行节点写入各自独立的业务字段，避免状态冲突。

```mermaid
flowchart TD
    S([START]) --> I[Intent Agent]
    I --> P[Policy Agent]
    I --> E[Employee Agent]
    I --> M[Material Agent]
    P --> V[Validation Agent]
    E --> V
    M --> V
    V -->|信息缺失| C[Clarification Agent]
    V -->|制度冲突| R[Reject Agent]
    V -->|校验通过| AR[Approval Router Agent]
    AR --> A[Action Agent]
    R --> AU[Audit Agent]
    A --> AU
    C --> X([END])
    AU --> X
```

## 规则校验与 RAG 的分工

RAG 负责回答“依据是什么”：从本地制度中找到相关条款、来源和摘要。规则引擎负责回答“能否执行”：结合金额、天数、权限、额度和材料进行稳定、可测试的判断。LLM 主要用于理解自然语言，不独自决定高风险审批结果。

当前内置规则包括：

- 年假申请超过剩余年假时驳回。
- 采购超过 5000 元进入部门负责人和财务审批，超过 10000 元增加总经理审批并标记高风险。
- 差旅预算超过员工默认额度时增加部门负责人审批。
- 远程办公每周超过 2 天时驳回。
- 招待费超过 1000 元时增加部门负责人和财务审批；缺少发票、客户名称或事由时先澄清。
- 制度依据不足时标记人工复核。

## 项目结构

```text
ApprovalAI/
├── app.py                     # Streamlit 企业工作台
├── approval_graph.py          # LangGraph 拓扑与运行入口
├── agents/                    # 10 个 Agent 节点
├── services/                  # 状态、检索、员工、材料和 LLM 服务
├── knowledge/                 # 企业私有制度知识库
├── tests/                     # 规则与路由测试
├── .streamlit/config.toml     # 界面主题
├── .env.example
└── requirements.txt
```

## 本地运行

建议使用 Python 3.11 或更高版本。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

打开终端输出的本地地址，默认通常为 `http://localhost:8501`。

## 模型配置

在 `.env` 中配置：

```dotenv
OPENAI_API_KEY=
OPENAI_API_BASE=https://api.openai.com/v1
MODEL_NAME=gpt-4o-mini
```

不填写 `OPENAI_API_KEY` 时，系统会使用本地规则完成意图识别、字段提取、制度检索、审批路由和 Mock 提交，完整 Demo 不依赖外部模型。

## 示例输入与结果

### 合规采购

输入：

```text
采购一台 8000 元的笔记本，用于研发测试，有报价单。
```

结果：识别为采购申请，核验采购权限，命中采购制度，生成“部门负责人 -> 财务”审批链并创建 `APR-日期-序号` 格式的 Mock 审批单。

### 材料不足

输入：

```text
我要报销 1200 元客户招待费。
```

结果：进入 Clarification Agent，要求补充发票、客户名称和招待事由，本轮不提交审批。

### 制度冲突

输入：

```text
我申请每周 3 天居家办公，因为通勤较远，工作安排不变。
```

结果：命中每周最多 2 天的制度限制，进入 Reject Agent，生成驳回原因和修改建议，并写入审计日志。

## 测试

```powershell
pytest -q
python -m compileall agents services approval_graph.py app.py
```

## 后续扩展

- 接入飞书、钉钉、企业微信或 OA 的真实审批 API。
- 接入 HR 系统获取假期、职位和组织关系。
- 接入财务或 ERP 获取预算、成本中心和供应商信息。
- 接入统一身份与权限系统，实现多员工、多角色校验。
- 引入向量数据库、制度版本管理和更精细的引用定位。
- 使用 LangGraph interrupt 增加 Human-in-the-loop 人工复核。
- 持久化审批状态、执行轨迹和审计日志。
