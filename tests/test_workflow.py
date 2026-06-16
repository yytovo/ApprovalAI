from approval_graph import run_approval


def test_parallel_checks_merge_into_approval_flow():
    result = run_approval("采购一台 8000 元的笔记本，用于研发测试，有报价单。")
    agents = {event["agent"] for event in result["execution_trace"]}
    assert {"Policy Agent", "Employee Agent", "Material Agent"}.issubset(agents)
    assert result["route_decision"] == "approval"
    assert result["action_result"]["approval_id"].startswith("APR-")
    assert [step["approver"] for step in result["approval_chain"]] == ["王总", "财务审批岗"]


def test_missing_material_routes_to_clarification():
    result = run_approval("我要报销 1200 元客户招待费。")
    assert result["route_decision"] == "clarification"
    assert "发票" in result["missing_materials"]
    assert not result.get("action_result")


def test_policy_violation_routes_to_reject():
    result = run_approval("我想申请每周 3 天居家办公，因为通勤较远，工作安排不变。")
    assert result["route_decision"] == "reject"
    assert result["validation_result"]["is_compliant"] is False
    assert result["audit_log"]["submitted"] is False


def test_leave_over_balance_is_rejected():
    result = run_approval("我想请 8 天年假，因为家庭安排，时间是下周开始。")
    assert result["route_decision"] == "reject"
    assert "超过剩余" in result["final_answer"]
