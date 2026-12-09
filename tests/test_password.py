import unittest

from password import hash_password, verify_password


class PasswordTests(unittest.TestCase):
    def test_hash_password_verifies_correct_password(self):
        stored = hash_password("correct horse")

        self.assertTrue(verify_password("correct horse", stored))

    def test_hash_password_rejects_incorrect_password(self):
        stored = hash_password("correct horse")

        self.assertFalse(verify_password("wrong password", stored))

    def test_hash_password_uses_a_fresh_salt(self):
        first = hash_password("same password")
        second = hash_password("same password")

        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
