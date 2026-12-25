"""只约束码长、前缀性质和可逆性，不预设某个符号的具体码字。"""
from collections import Counter
from math import log2

import pytest
from huffman import huffman as hf


def test_reference_lengths_and_efficiency():
    freq = dict(zip("ABCDE", (0.40, 0.30, 0.15, 0.10, 0.05)))
    code = hf.build_code(freq)
    assert [len(code[s]) for s in freq] == [1, 2, 3, 4, 4]
    length = sum(p * len(code[s]) for s, p in freq.items())
    entropy = -sum(p * log2(p) for p in freq.values())
    assert length == pytest.approx(2.05)
    assert 100 * entropy / length == pytest.approx(98.0, abs=0.05)


def test_tree_prefix_free_with_equal_weights():
    freq = dict.fromkeys("abcdxy", 1)
    code = hf.build_code(freq)
    assert code.keys() == freq.keys()
    assert all(word and set(word) <= {"0", "1"} for word in code.values())
    assert all(not code[b].startswith(code[a]) for a in code for b in code if a != b)
    assert code == hf.build_code(dict(reversed(list(freq.items()))))


def test_tree_empty_and_single():
    # 空串没有叶子。单符号占 1 bit，解码时无需另存原文长度。
    assert hf.build_code({}) == {}
    assert len(hf.build_code({"甲": 5})["甲"]) == 1


@pytest.mark.parametrize("weight", [0, -1, float("nan"), float("inf")])
def test_tree_rejects_invalid_weights(weight):
    with pytest.raises(ValueError):
        hf.build_code({"a": weight})


@pytest.mark.parametrize("text", ["", "AAAAA", "ABRACADABRA", "分割 🧠\n图像\t分割"])
def test_round_trip(text):
    code = hf.build_code(Counter(text))
    bits = hf.encode(text, code)
    assert set(bits) <= {"0", "1"}
    assert len(bits) == sum(len(code[c]) for c in text)
    assert hf.decode(bits, code) == text


def test_unknown_symbol():
    with pytest.raises(ValueError):
        hf.encode("x", hf.build_code({"a": 1}))


def test_decode_rejects_invalid_or_partial_data():
    for bits in ("2", "1", "11"):
        with pytest.raises(ValueError):
            hf.decode(bits, {"a": "0", "b": "10"})
    with pytest.raises(ValueError):
        hf.decode("0", {})


def test_rejects_ambiguous_tables():
    for table in ({"a": "0", "b": "01"}, {"a": "00", "b": "0"},
                  {"a": "1", "b": "1"}, {"a": ""}, {"a": "2"}):
        with pytest.raises(ValueError):
            hf.decode("", table)


def test_file_preserves_unicode_and_newlines(tmp_path):
    path = tmp_path / "输入.txt"
    text = "结节\r\n背景\n结节"
    path.write_bytes(text.encode("utf-8"))
    original, freq = hf.read_text(path)
    assert original == text
    assert freq == Counter(text)
    code = hf.build_code(freq)
    assert hf.decode(hf.encode(original, code), code) == original
