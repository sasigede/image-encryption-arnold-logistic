"""基础单元测试：python -m unittest discover -s tests -v"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cipher import (  # noqa: E402
    arnold_decrypt,
    arnold_encrypt,
    combined_decrypt,
    combined_encrypt,
    logistic_decrypt,
    logistic_encrypt,
)


class TestCipher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(2026)
        cls.img = rng.integers(0, 256, size=(64, 64, 3), dtype=np.uint8)

    def test_arnold_roundtrip(self):
        c = arnold_encrypt(self.img, a=1, b=1, iterations=5)
        self.assertFalse(np.array_equal(c, self.img))
        self.assertTrue(np.array_equal(arnold_decrypt(c, a=1, b=1, iterations=5), self.img))

    def test_arnold_requires_square(self):
        with self.assertRaises(ValueError):
            arnold_encrypt(np.zeros((40, 60, 3), dtype=np.uint8))

    def test_logistic_roundtrip(self):
        c = logistic_encrypt(self.img, x0=0.372158, mu=3.999)
        self.assertFalse(np.array_equal(c, self.img))
        self.assertTrue(np.array_equal(logistic_decrypt(c, x0=0.372158, mu=3.999), self.img))

    def test_combined_roundtrip(self):
        c = combined_encrypt(self.img)
        self.assertFalse(np.array_equal(c, self.img))
        self.assertTrue(np.array_equal(combined_decrypt(c), self.img))

    def test_wrong_key_fails(self):
        c = logistic_encrypt(self.img, x0=0.372158, mu=3.999)
        wrong = logistic_decrypt(c, x0=0.372159, mu=3.999)
        self.assertFalse(np.array_equal(wrong, self.img))


if __name__ == "__main__":
    unittest.main()
