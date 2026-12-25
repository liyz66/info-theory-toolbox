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

