"""Fixture: test nghiệp vụ gắn annotation @rule.

Mỗi test ghi rõ nó kiểm chứng rule nào. tools/run_checks.py đọc các annotation
này để biết rule L2 đến L4 đã có bằng chứng trên code.
"""

import unittest

from approval import can_approve, edit_order, get_order_status_code, is_allowed

ORDER = {"id": 1, "created_by": 10}


class ApprovalTest(unittest.TestCase):
    # @rule PRN-001.R1
    def test_unknown_role_is_denied_by_default(self):
        self.assertFalse(is_allowed("intern", "orders.approve"))
        self.assertFalse(is_allowed("manager", "orders.delete"))

    # @rule SPEC-ORD-004.R1
    def test_only_manager_can_approve(self):
        self.assertTrue(can_approve({"id": 20, "role": "manager"}, ORDER))
        self.assertFalse(can_approve({"id": 20, "role": "staff"}, ORDER))

    # @rule SPEC-ORD-004.R2
    def test_creator_cannot_approve_own_order(self):
        self.assertFalse(can_approve({"id": 10, "role": "manager"}, ORDER))

    # @rule SPEC-ORD-004.R3
    def test_editing_submitted_order_returns_it_to_draft(self):
        submitted = {"id": 1, "status": "submitted", "total": 100}
        self.assertEqual(edit_order(submitted, {"total": 120})["status"], "draft")
        approved = {"id": 2, "status": "approved", "total": 100}
        self.assertEqual(edit_order(approved, {"total": 120})["status"], "approved")

    # @rule STD-API-013.R1
    def test_forbidden_order_looks_like_missing_order(self):
        order = {"id": 1, "viewers": {10}}
        self.assertEqual(get_order_status_code({"id": 10}, order), 200)
        self.assertEqual(get_order_status_code({"id": 99}, order), get_order_status_code({"id": 99}, None))


if __name__ == "__main__":
    unittest.main()
