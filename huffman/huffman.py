"""按 Unicode 字符编解码。码表由收发双方共享，位串用 0/1 字符表示。"""
from collections import Counter
from fractions import Fraction
from heapq import heapify, heappop, heappush
from itertools import count
from math import log2
from pathlib import Path


def build_code(freq):
    """以正频数或概率建树。同权时先按字符，后按节点创建顺序取出。"""
    queue, serial = [], count()
    if any(not isinstance(s, str) or len(s) != 1 for s in freq):
        raise ValueError("符号必须为单个字符")
    for ch, w in sorted(freq.items()):
        weight = Fraction(str(w))  # 按十进制比较，避免 0.10 + 0.05 偏离 0.15
        if weight <= 0:
            raise ValueError("权重必须是有限正数")
        queue.append((weight, next(serial), ch))
    if not queue:
        return {}
    heapify(queue)
    while len(queue) > 1:
        a, _, left = heappop(queue)
        b, _, right = heappop(queue)
        heappush(queue, (a + b, next(serial), (left, right)))
    return _walk(queue[0][2])


def _walk(root):
    """迭代遍历，避免长路径触发递归深度限制。"""
    code, stack = {}, [(root, "")]
    while stack:
        node, prefix = stack.pop()
        if isinstance(node, str):
            code[node] = prefix or "0"  # 只有根节点时，仍须保留重复次数
        else:
            left, right = node
            stack.extend([(right, prefix + "1"), (left, prefix + "0")])
    return code

def _trie(code):
    """构造解码树。在插入时拒绝重复码字和任一方向的前缀冲突。"""
    root = {}
    for ch, word in code.items():
        if not isinstance(ch, str) or len(ch) != 1:
            raise ValueError("符号必须为单个字符")
        if not isinstance(word, str) or not word or set(word) - {"0", "1"}:
            raise ValueError("码字应为非空二进制串")
        node = root
        for bit in word:
            if "char" in node:
                raise ValueError("已有短码是新码字的前缀")
            node = node.setdefault(bit, {})
        if node:
            raise ValueError("码字重复或新码字是已有长码的前缀")
        node["char"] = ch
    return root


def encode(text, code):
    """把字符替换为对应码字。未知字符不能跳过。"""
    _trie(code)
    try:
        return "".join(code[ch] for ch in text)
    except KeyError as exc:
        raise ValueError(f"码表中没有字符 {exc.args[0]!r}") from exc


def decode(bits, code):
    """逐位走树，每到叶节点输出一个字符并回到根节点。"""
    root = node = _trie(code)
    chars = []
    for pos, bit in enumerate(bits, 1):
        if bit not in ("0", "1") or bit not in node:
            raise ValueError(f"第 {pos} 位无效或无匹配路径")
        node = node[bit]
        if "char" in node:
            chars.append(node["char"])
            node = root
    if node is not root:
        raise ValueError("位串在码字中途结束")
    return "".join(chars)

def read_text(path):
    """读取 UTF-8 文本；不折叠 CRLF，不删除空格或行末换行。"""
    with Path(path).open(encoding="utf-8", newline="") as file:
        text = file.read()
    return text, Counter(text)


def statistics(freq, code):
    """返回熵、平均码长和效率。空集的效率记为 None。"""
    total = sum(freq.values())
    if not total:
        return 0.0, 0.0, None
    entropy = -sum((n/total) * log2(n/total) for n in freq.values())
    length = sum(n * len(code[ch]) for ch, n in freq.items()) / total
    return abs(entropy), length, entropy / length if entropy else 0.0

