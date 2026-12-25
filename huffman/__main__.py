"""命令行入口：python -m huffman [文本路径] [--table]。"""
import argparse
from collections import Counter
from .huffman import build_code, decode, encode, read_text, statistics


def main():
    cli = argparse.ArgumentParser(description="哈夫曼编码与还原检验")
    cli.add_argument("file", nargs="?", help="UTF-8 文本路径；省略时运行课件样本")
    cli.add_argument("--table", action="store_true", help="打印频数及码表")
    args = cli.parse_args()
    if args.file:
        text, freq = read_text(args.file)
    else:
        text = "A"*8 + "B"*6 + "C"*3 + "D"*2 + "E"
        freq = Counter(text)
    code = build_code(freq)
    bits = encode(text, code)
    if decode(bits, code) != text:
        raise RuntimeError("往返校验失败")
    h, length, ratio = statistics(freq, code)
    print(f"字符数 {len(text)}，不同符号 {len(freq)}，位串长度 {len(bits)} bit")
    print(f"熵 {h:.6f}，平均码长 {length:.6f}，差距 {length-h:.6f} bit/字符")
    print("编码效率", "无定义" if ratio is None else f"{ratio:.3%}", "  往返校验通过")
    if args.table:
        for ch, n in freq.most_common():
            print(f"{ch!r}  频数 {n}  码长 {len(code[ch])}  码字 {code[ch]}")


if __name__ == "__main__":
    main()
