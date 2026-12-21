"""Fixture: test nghiệp vụ gắn annotation @rule.

Mỗi test ghi rõ nó kiểm chứng rule nào. tools/run_checks.py đọc các annotation
này để biết rule L2 đến L4 đã có bằng chứng trên code.
"""

import unittest

from approval import can_approve, is_allowed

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


if __name__ == "__main__":
    unittest.main()
