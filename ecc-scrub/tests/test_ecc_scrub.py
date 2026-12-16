import unittest
from itertools import combinations

from ecc_scrub import TOTAL_BITS, decode, encode, scrub


class EccScrubTests(unittest.TestCase):
    def test_boundary_data_round_trip(self):
        for data in (0, 1, 0xFFFFFFFF, 0x80000000, 0xAAAAAAAA):
            with self.subTest(data=data):
                result = decode(encode(data))
                self.assertEqual(result.data, data)
                self.assertEqual(result.status, "clean")

    def test_every_single_bit_is_corrected(self):
        original = encode(0x12345678)
        for bit in range(TOTAL_BITS):
            with self.subTest(bit=bit):
                result = decode(original ^ (1 << bit))
                self.assertEqual(result.data, 0x12345678)
                self.assertEqual(result.corrected_codeword, original)
                self.assertTrue(result.scrub_write)

    def test_every_double_bit_is_detected(self):
        original = encode(0xA5A55A5A)
        for first, second in combinations(range(TOTAL_BITS), 2):
            result = decode(original ^ (1 << first) ^ (1 << second))
            self.assertEqual(result.status, "double_error")
            self.assertFalse(result.data_valid)

    def test_overall_parity_bit_is_corrected(self):
        original = encode(7)
        result = decode(original ^ (1 << 38))
        self.assertEqual(result.corrected_codeword, original)
        self.assertEqual(result.syndrome, 0)

    def test_scrubber_rewrites_corrected_word(self):
        original = encode(0xCAFEBABE)
        output, counts = scrub([original ^ (1 << 12)])
        self.assertEqual(output, [original])
        self.assertEqual(counts["corrected"], 1)

    def test_scrubber_does_not_rewrite_double_error(self):
        damaged = encode(9) ^ 0b11
        output, counts = scrub([damaged])
        self.assertEqual(output, [damaged])
        self.assertEqual(counts["double_error"], 1)

    def test_three_bit_limit_is_visible(self):
        result = decode(encode(0) ^ 0b111)
        self.assertEqual(result.status, "corrected")
        self.assertNotEqual(result.data, 0)

    def test_out_of_range_data_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "32 bits"):
            encode(1 << 32)

    def test_out_of_range_codeword_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "39 bits"):
            decode(1 << 39)


if __name__ == "__main__":
    unittest.main()

