import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "roles" / "zammad_settings" / "library"))
import zammad_object as module  # noqa: E402

GROUP = {"id": 1, "name": "Users", "note": None, "active": True, "follow_up_possible": "yes"}
ROLE = {"id": 1, "name": "Agent", "permissions": ["b", "a"], "groups": {"Users": ["full"]}}


class Differences(unittest.TestCase):
    def test_equal_values_in_another_form(self):
        self.assertEqual(module.differences({"name": "Users", "note": ""}, GROUP), ({}, {}))
        self.assertEqual(module.differences({"permissions": ["a", "b"], "groups": {"Users": "full"}}, ROLE), ({}, {}))

    def test_reports_only_what_differs(self):
        self.assertEqual(
            module.differences({"name": "Users", "active": False}, GROUP), ({"active": True}, {"active": False})
        )

    def test_removed_group_access_is_a_difference(self):
        self.assertEqual(module.differences({"groups": {}}, ROLE)[1], {"groups": {}})


class Problems(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(module.problems("groups", {"name": "x", "active": False, "signature": "s"}, GROUP), [])

    def test_unknown_read_only_and_unquoted(self):
        desired = {"ntoe": "typo", "id": 5, "follow_up_possible": True}
        self.assertEqual(len(module.problems("groups", desired, GROUP)), 3)

    def test_wrong_structure(self):
        self.assertEqual(len(module.problems("roles", {"permissions": "a", "groups": ["Users"]}, ROLE)), 2)


class Find(unittest.TestCase):
    def test_ignores_case(self):
        self.assertIs(module.find([GROUP], "users"), GROUP)
        self.assertIsNone(module.find([GROUP], "Other"))


if __name__ == "__main__":
    unittest.main()
