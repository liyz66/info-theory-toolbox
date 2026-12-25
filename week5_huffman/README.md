# 信息论实践工具箱

第 5 周实现了一个按 Unicode 字符统计频率、构造码表并验证无损还原的哈夫曼编码器。核心程序只依赖 Python 标准库。测试环境为 Windows、Python 3.14.4。

## 运行示例

在仓库根目录执行 `cd week5_huffman`，再选择以下命令。

```bash
python -m huffman --table
python -m huffman examples/medical.txt
```

第一条命令用 20 个字符构造课件的概率分布并打印码表。第二条读取第 2 周报告的两段正文，换成其他 UTF-8 文件路径即可分析自己的文本。空格、换行和标点均参与统计。

| 样本 | 字符数 | 不同符号 | 熵（bit/字符） | 平均码长（bit/字符） | 效率 | 编码位数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 课件五符号 | 20 | 5 | 2.008695 | 2.050000 | 97.985% | 41 |
| 医学图像处理报告节选 | 207 | 115 | 6.438285 | 6.487923 | 99.235% | 1343 |

效率为熵除以平均码长。示例统计的是码字拼接后的理论位数，未含码表、文件头与补齐字节的开销。程序用字符串展示位串，不能按该字符串在磁盘上的大小估算压缩率。

## 调用模块

```python
from collections import Counter
from huffman.huffman import build_code, encode, decode, statistics

text = "病灶与背景，病灶"
freq = Counter(text)
code = build_code(freq)
bits = encode(text, code)
assert decode(bits, code) == text
print(code, bits, statistics(freq, code))
```

- `build_code(freq)` 接收单字符到正频数或概率的映射。每次取出权重最小的两个节点，合并后放回最小堆。
- `encode(text, code)` 返回 0/1 位串。解码时需共享码表。遇到未知字符、重复码字或前缀冲突会抛出 `ValueError`。
- `decode(bits, code)` 逐位走树，抵达叶子后回到根。遇到非法路径或残缺的尾码会报错。
- `read_text(path)` 返回原文和频数表，保留换行形式。`statistics(freq, code)` 返回熵、平均码长和效率。

空文本使用空码表，编码和解码结果均为空，效率无定义。单一字符使用一位码字以保留重复次数，此时熵为零，平均码长为 1。

## 课件样本如何合并

以 0.40、0.30、0.15、0.10、0.05 为权重，依次合并：

1. 0.05 + 0.10 = 0.15
2. 0.15 + 0.15 = 0.30
3. 0.30 + 0.30 = 0.60
4. 0.40 + 0.60 = 1.00

叶子深度依次为 1、2、3、4、4，加权平均为 2.05 bit/符号。交换左右分支会改变码字，但保留叶子深度。同权节点也可能有多种选择。实现使用字符排序和递增编号稳定地处理同权，测试不要求固定某套码字。

## 自动测试

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m pytest --html=report.html --self-contained-html
```

最后一条用于生成可选的测试报告。共 18 项测试，覆盖前缀性质、课件数值、空输入、单符号、中文与换行、异常输入及真实文本的编码位数。

## 项目结构

下表中的路径相对于 `week5_huffman` 目录。

| 路径 | 内容 |
| --- | --- |
| `huffman/huffman.py` | 建树、编码、解码与统计函数 |
| `huffman/__main__.py` | 命令行入口 |
| `tests/` | 编解码与统计测试 |
| `examples/medical.txt` | 第 2 周报告节选，两段间保留一个换行 |
| `./` | 第 5 章上半、AI 协作记录和测试截图 |
| `../week2_entropy/`、`../week3_capacity/`、`../week4_kaggle/` | 前几周的熵实验、信道演示和特征选择实验。第 4 周原始数据需自行从 Kaggle 获取 |

