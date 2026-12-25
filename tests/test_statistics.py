"""验证统计结果与实际位数，不绑定某一棵哈夫曼树。"""
from collections import Counter
from pathlib import Path

import pytest
from huffman import huffman as hf


def test_reference_statistics():
    freq = dict(zip("ABCDE", (8, 6, 3, 2, 1)))
    h, length, efficiency = hf.statistics(freq, hf.build_code(freq))
    assert h == pytest.approx(2.00869496956)
    assert length == pytest.approx(2.05)
    assert efficiency == pytest.approx(0.9798512)


def test_degenerate_statistics():
    assert hf.statistics({}, {}) == (0.0, 0.0, None)
    assert hf.statistics({"甲": 3}, hf.build_code({"甲": 3})) == (0.0, 1.0, 0.0)


def test_real_text_bit_count():
    sample = Path(__file__).resolve().parents[1] / "examples" / "medical.txt"
    text, freq = hf.read_text(sample)
    assert freq == Counter(text)
    code = hf.build_code(freq)
    h, length, efficiency = hf.statistics(freq, code)
    bits = hf.encode(text, code)
    assert len(bits) == pytest.approx(length * len(text))
    assert h <= length < h + 1
    assert 0 < efficiency <= 1
    assert hf.decode(bits, code) == text
