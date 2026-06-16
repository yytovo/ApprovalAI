from __future__ import annotations


MOCK_EMPLOYEE = {
    "employee_id": "EMP-10086",
    "name": "张三",
    "department": "产品研发部",
    "level": "普通员工",
    "direct_manager": "李经理",
    "department_head": "王总",
    "hr_partner": "陈HR",
    "remaining_annual_leave_days": 5,
    "default_travel_budget": 3000,
    "has_procurement_permission": True,
    "cost_center": "CC-RD-01",
}


def get_current_employee() -> dict:
    return dict(MOCK_EMPLOYEE)
