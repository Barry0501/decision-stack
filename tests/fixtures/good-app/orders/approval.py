"""Fixture: logic duyệt đơn tối giản, để minh họa test gắn @rule."""

PERMISSIONS = {"manager": {"orders.approve"}}


def is_allowed(role: str, permission: str) -> bool:
    # Không có quyền nào được cấp tường minh thì từ chối.
    return permission in PERMISSIONS.get(role, set())


def can_approve(user: dict, order: dict) -> bool:
    if not is_allowed(user["role"], "orders.approve"):
        return False
    return user["id"] != order["created_by"]
