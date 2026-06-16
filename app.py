from __future__ import annotations

import json

import streamlit as st

from approval_graph import stream_approval


st.set_page_config(page_title="ApprovalAI", page_icon="A", layout="wide")

st.markdown(
    """
<style>
    .stApp { background: #f5f7fa; color: #182230; }
    .block-container { max-width: 1380px; padding-top: 1.4rem; padding-bottom: 3rem; }
    h1, h2, h3 { letter-spacing: 0; color: #132238; }
    h1 { font-size: 1.75rem !important; margin-bottom: 0.1rem !important; }
    [data-testid="stHeader"] { background: rgba(245,247,250,.92); }
    [data-testid="stSidebar"] { background: #17253a; }
    [data-testid="stSidebar"] * { color: #f7f9fc; }
    [data-testid="stSidebar"] .stButton button { background: #263a55; border-color: #405673; color: white; }
    [data-testid="stMetric"] { background: white; border: 1px solid #dce3ec; padding: .75rem 1rem; border-radius: 6px; }
    .approval-header { border-bottom: 1px solid #d8e0e9; padding-bottom: .9rem; margin-bottom: 1rem; }
    .approval-subtitle { color: #5b6878; font-size: .95rem; }
    .section-label { color: #526174; font-size: .78rem; font-weight: 700; text-transform: uppercase; margin-bottom: .35rem; }
    .result-panel { background: white; border: 1px solid #dce3ec; border-radius: 6px; padding: 1rem 1.1rem; }
    .route-step { border-left: 3px solid #167d67; padding: .35rem .7rem; margin: .35rem 0; background: #f3faf8; }
    .policy-source { color: #586779; font-size: .8rem; }
    .stTabs [data-baseweb="tab-list"] { gap: 1rem; border-bottom: 1px solid #d8e0e9; }
    .stTabs [data-baseweb="tab"] { padding-left: 0; padding-right: 0; }
    button { border-radius: 5px !important; }
</style>
""",
    unsafe_allow_html=True,
)


EXAMPLES = [
    "我下周去上海出差 3 天，预算 3500 元，有发票、有行程单，因为客户现场支持，可以报销吗？",
    "我想请 3 天年假，因为家庭安排，时间是下周一到周三。",
    "采购一台 8000 元的笔记本，用于研发测试，有报价单。",
    "我申请每周 3 天居家办公，因为通勤较远，工作安排不变。",
    "我要报销 1200 元客户招待费，有发票，客户名称星河科技，事由是项目验收。",
]

NODE_LABELS = {
    "intent": "意图识别",
    "policy": "制度检索",
    "employee": "员工权限核验",
    "material": "材料完整性检查",
    "validation": "合规校验",
    "clarification": "补充信息",
    "reject": "驳回处理",
    "approval_router": "审批链生成",
    "action": "模拟提交",
    "audit": "审计归档",
}

FIELD_LABELS = {
    "amount": "金额",
    "city": "城市",
    "travel_days": "出差天数",
    "leave_days": "请假天数",
    "item": "采购物品",
    "time": "时间",
    "has_invoice": "是否有发票",
    "has_contract": "是否有合同",
    "has_quote": "是否有报价单",
    "has_itinerary": "是否有行程单",
    "reason": "申请原因",
    "purpose": "用途",
    "customer_name": "客户名称",
    "remote_days_per_week": "每周远程天数",
    "work_plan": "工作安排",
}

EMPLOYEE_LABELS = {
    "employee_id": "员工编号",
    "name": "姓名",
    "department": "部门",
    "level": "职级",
    "direct_manager": "直属经理",
    "department_head": "部门负责人",
    "hr_partner": "HR 对接人",
    "remaining_annual_leave_days": "剩余年假",
    "default_travel_budget": "单次差旅额度",
    "has_procurement_permission": "采购申请权限",
    "cost_center": "成本中心",
}

AUDIT_LABELS = {
    "timestamp": "记录时间",
    "decision_basis": "判断依据",
    "route_path": "流程路径",
    "submitted": "是否提交审批",
}


def render_json(data) -> None:
    st.code(json.dumps(data, ensure_ascii=False, indent=2), language="json")


def format_value(key: str, value) -> str:
    if isinstance(value, bool):
        return "是" if value else "否"
    if value is None or value == "":
        return "未提供"
    if key in {"amount", "default_travel_budget"}:
        return f"{value:,.0f} 元"
    if key in {"travel_days", "leave_days", "remaining_annual_leave_days"}:
        return f"{value} 天"
    if isinstance(value, list):
        return "、".join(str(item) for item in value) if value else "无"
    return str(value)


def render_key_values(data: dict, labels: dict[str, str]) -> None:
    items = [(key, value) for key, value in data.items() if key in labels]
    for offset in range(0, len(items), 2):
        columns = st.columns(2)
        for column, (key, value) in zip(columns, items[offset : offset + 2]):
            with column:
                st.caption(labels[key])
                st.markdown(f"**{format_value(key, value)}**")


def render_raw_data(data: dict) -> None:
    with st.expander("查看原始数据（JSON）"):
        render_json(data)


def render_results(result: dict) -> None:
    validation = result.get("validation_result", {})
    route = result.get("route_decision", "-")
    route_names = {"approval": "进入审批", "clarification": "待补充", "reject": "已驳回"}
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("申请类型", result.get("intent_type", "-"))
    c2.metric("风险等级", validation.get("risk_level", "-"))
    c3.metric("路由结果", route_names.get(route, route))
    c4.metric("制度命中", f"{len(result.get('policy_context', []))} 项")

    st.markdown("### 处理结论")
    if route == "approval":
        st.success(result.get("final_answer", ""))
    elif route == "reject":
        st.error(result.get("final_answer", ""))
    else:
        st.warning(result.get("final_answer", ""))

    tabs = st.tabs(["意图", "制度依据", "员工画像", "材料检查", "合规校验", "审批链", "审批单", "审计日志"])
    with tabs[0]:
        st.markdown(f"#### {result.get('intent_type', '未识别')}")
        fields = result.get("extracted_fields", {})
        if fields:
            render_key_values(fields, FIELD_LABELS)
        else:
            st.info("本次请求未提取到明确的结构化字段。")
        render_raw_data({"intent_type": result.get("intent_type"), "extracted_fields": fields})
    with tabs[1]:
        hits = result.get("policy_context", [])
        if not hits:
            st.info("未命中可靠制度，已标记人工复核。")
        for hit in hits:
            with st.expander(hit.get("title", "制度条款"), expanded=True):
                st.write(hit.get("summary", ""))
                for clause in hit.get("clauses", []):
                    st.markdown(f"- {clause}")
                st.caption(f"来源：{hit.get('source', '-')} | 检索分：{hit.get('score', 0)}")
    with tabs[2]:
        profile = result.get("employee_profile", {})
        st.markdown(f"#### {profile.get('name', '未知员工')} · {profile.get('department', '未知部门')}")
        render_key_values(profile, EMPLOYEE_LABELS)
        render_raw_data(profile)
    with tabs[3]:
        left, right = st.columns(2)
        with left:
            st.markdown("**所需材料**")
            for item in result.get("material_requirements", []):
                st.markdown(f"- {item}")
        with right:
            st.markdown("**缺失材料**")
            missing = result.get("missing_materials", [])
            if missing:
                for item in missing:
                    st.markdown(f"- {item}")
            else:
                st.success("材料齐全")
    with tabs[4]:
        summary = validation.get("validation_summary", "暂无校验结论")
        if not validation.get("is_compliant", True):
            st.error(summary)
        elif validation.get("needs_clarification"):
            st.warning(summary)
        else:
            st.success(summary)
        v1, v2, v3 = st.columns(3)
        v1.metric("合规结果", "通过" if validation.get("is_compliant") else "不通过")
        v2.metric("风险等级", validation.get("risk_level", "-").upper())
        v3.metric("人工复核", "需要" if validation.get("requires_human_review") else "不需要")
        if validation.get("risk_items"):
            st.markdown("**风险提示**")
            for item in validation["risk_items"]:
                st.markdown(f"- {item}")
        if validation.get("violations"):
            st.markdown("**制度冲突**")
            for item in validation["violations"]:
                st.markdown(f"- {item}")
        render_raw_data(validation)
    with tabs[5]:
        chain = result.get("approval_chain", [])
        if chain:
            for index, step in enumerate(chain, 1):
                st.markdown(
                    f"<div class='route-step'><strong>{index}. {step['approver']}</strong><br>{step['reason']}</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("本轮未生成审批链。")
    with tabs[6]:
        action = result.get("action_result")
        if action:
            with st.container(border=True):
                st.markdown(f"#### {action['approval_id']}")
                st.markdown(f"**申请人：** {action['applicant']}  \n**类型：** {action['application_type']}  \n**状态：** {action['status']}")
                st.markdown(f"**审批链：** {action['approval_chain']}")
                st.code(action["mock_url"], language=None)
        else:
            st.info("申请未提交。")
    with tabs[7]:
        audit = result.get("audit_log", {})
        render_key_values(audit, AUDIT_LABELS)
        sources = audit.get("policy_sources", [])
        if sources:
            st.markdown("**引用制度**")
            for source in sources:
                st.markdown(f"- `{source}`")
        risks = audit.get("risk_items", [])
        if risks:
            st.markdown("**留痕风险项**")
            for risk in risks:
                st.markdown(f"- {risk}")
        render_raw_data(audit)


with st.sidebar:
    st.markdown("## ApprovalAI")
    st.caption("企业制度与智能审批工作台")
    st.markdown("### 示例申请")
    for index, example in enumerate(EXAMPLES):
        if st.button(example, key=f"example-{index}", use_container_width=True):
            st.session_state["query"] = example
    st.divider()
    st.markdown("### 当前演示身份")
    st.write("张三 · 产品研发部")
    st.caption("普通员工 | EMP-10086")

st.markdown(
    """
<div class="approval-header">
  <h1>审批智能工作台</h1>
  <div class="approval-subtitle">将自然语言申请转换为有制度依据、可路由、可审计的企业审批流程</div>
</div>
""",
    unsafe_allow_html=True,
)

query = st.text_area(
    "申请或制度问题",
    key="query",
    height=110,
    placeholder="例如：采购一台 8000 元的笔记本，用于研发测试，有报价单。",
)
run = st.button("开始智能审批", type="primary", disabled=not query.strip())

if run:
    latest = {}
    with st.status("正在编排多 Agent 审批流程", expanded=True) as status:
        for node_name, update, state in stream_approval(query):
            latest = state
            label = NODE_LABELS.get(node_name, node_name)
            trace = update.get("execution_trace", [])
            summary = trace[-1].get("summary", "执行完成") if trace else "执行完成"
            st.write(f"{label}：{summary}")
        status.update(label="审批工作流执行完成", state="complete", expanded=False)
    st.session_state["last_result"] = latest

if st.session_state.get("last_result"):
    render_results(st.session_state["last_result"])
    with st.expander("查看 Agent 执行轨迹"):
        for index, event in enumerate(st.session_state["last_result"].get("execution_trace", []), 1):
            st.markdown(f"**{index}. {event['agent']}**  ")
            st.write(event["summary"])
