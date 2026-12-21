"""Fixture: logic duyệt đơn tối giản, để minh họa test gắn @rule."""

PERMISSIONS = {"manager": {"orders.approve"}}


def is_allowed(role: str, permission: str) -> bool:
    # Không có quyền nào được cấp tường minh thì từ chối.
    return permission in PERMISSIONS.get(role, set())


def can_approve(user: dict, order: dict) -> bool:
    if not is_allowed(user["role"], "orders.approve"):
        return False
    return user["id"] != order["created_by"]


def edit_order(order: dict, changes: dict) -> dict:
    """Sửa đơn. Đơn đang chờ duyệt thì quay về draft để được duyệt lại."""
    updated = {**order, **changes}
    if order["status"] == "submitted":
        updated["status"] = "draft"
    return updated


def get_order_status_code(user: dict, order: dict | None) -> int:
    """Mã HTTP khi xem một đơn. Không có quyền xem thì trả như thể đơn không tồn tại."""
    if order is None or user["id"] not in order["viewers"]:
        return 404
    return 200
