# 基于 Arnold 置乱与 Logistic 混沌扩散的图像加密

课程《网络空间安全概论》结题报告配套代码。实现了图像安全主题下的两种算法及其组合：

1. **Arnold 猫映射置乱**（加密：正向置换；解密：逆置换）
2. **Logistic 混沌加取模链扩散**（加密：前向 + 后向链；解密：逆后向 + 逆前向）
3. **两级组合方案**：先 Arnold 置乱，再 Logistic 扩散（默认）

## 1. 运行环境

- Python 3.9 及以上（实验环境：Windows 11，numpy 2.3.5、Pillow 12.3.0、matplotlib 3.11.2）
- 依赖安装：

```bash
pip install -r requirements.txt
```

（若只需加解密、不需要重新生成实验图，matplotlib 也可以不装；`experiment.py` 才需要它。）

## 2. 目录结构

```
image-encryption-arnold-logistic/
├── cipher/
│   ├── __init__.py        # 导出接口
│   ├── arnold.py          # Arnold 猫映射正/逆变换
│   ├── logistic.py        # Logistic 序列、两段密钥流、加取模链扩散与逆扩散
│   ├── scheme.py          # 两级组合方案
│   └── metrics.py         # 熵、χ²、相关性、NPCR、UACI、PSNR
├── samples/
│   └── lena.png           # 测试样例（512×512 RGB，课程 PPT 中的 Lena 图）
├── encrypt.py             # 命令行加解密程序
├── experiment.py          # 一键运行全部实验，生成 results/ 下的图表与数据
├── tests/
│   └── test_cipher.py     # 5 个单元测试
├── results/               # 运行后生成：密文、解密图、指标 json、论文插图
├── requirements.txt
└── README.md
```

## 3. 输入与输出

| 项目 | 说明 |
|---|---|
| 输入 | 任意 RGB 图像（png/jpg/bmp 等，代码内部统一转换为 RGB）。使用 `arnold` 或 `combined` 模式时，**图像必须是正方形 N×N**（样例为 512×512）；非正方形请先裁剪/缩放，或改用 `--scheme logistic` |
| 输出（encrypt.py） | 密文图像 / 解密图像（PNG 无损保存） |
| 输出（experiment.py） | `results/metrics.json`（全部实验数据）、`results/fig_*.png`（论文插图）、`results/cipher_*.png`、`results/decrypted_*.png` |

## 4. 快速开始

在当前目录（`image_cipher/`）下执行：

```bash
# 1) 两级组合方案：加密 + 自动可逆性自检
python encrypt.py encrypt --input samples/lena.png --output results/cipher_combined.png --scheme combined

# 2) 解密
python encrypt.py decrypt --input results/cipher_combined.png --output results/decrypted_combined.png --scheme combined

# 3) 仅 Arnold 置乱 / 仅 Logistic 扩散
python encrypt.py encrypt --input samples/lena.png --output results/cipher_arnold.png --scheme arnold --a 1 --b 1 --t 5
python encrypt.py encrypt --input samples/lena.png --output results/cipher_logistic.png --scheme logistic --x0 0.372158 --mu 3.999

# 4) 一键运行全部实验（生成图表与 metrics.json）
python experiment.py

# 5) 运行单元测试
python -m unittest discover -s tests -v
```

### 命令行参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `mode` | — | `encrypt` 或 `decrypt` |
| `--input` / `--output` | — | 输入 / 输出图像路径 |
| `--scheme` | `combined` | `arnold`、`logistic` 或 `combined` |
| `--a`, `--b` | 1, 1 | Arnold 变换参数 |
| `--t` | 5 | Arnold 迭代次数（密钥的一部分） |
| `--x0` | 0.372158 | Logistic 初值（密钥的一部分） |
| `--mu` | 3.999 | Logistic 参数（密钥的一部分） |
| `--discard` | 1000 | 丢弃的暂态项数 |

## 5. 测试样例与预期结果

测试样例：`samples/lena.png`（512×512×3；取自课程课件《图像安全》章节的 Lena 图，仅用于课程实验）。

**加密自检**：加密命令会立即用同一密钥解密并与原图逐字节比较，预期打印：

```
encrypt 完成：combined，输入 512x512，输出 -> results/cipher_combined.png
可逆性自检：通过（PSNR = inf dB）
```

**单元测试**：预期 5 个测试全部通过：

```
Ran 5 tests in ~0.1s
OK
```

**实验指标**（`python experiment.py` 生成，机器性能相关的时间指标会有波动）：

| 指标 | 明文 | Arnold 置乱 | Logistic 扩散 | Arnold+Logistic |
|---|---|---|---|---|
| 信息熵（RGB 平均） | 7.2870 | 7.2870 | 7.9992 | 7.9994 |
| 直方图 χ²（RGB 平均） | 233719.5 | 233719.5 | 272.9 | 232.5 |
| 水平相关系数 r | 0.9737 | 0.0143 | 0.0025 | 0.0013 |
| NPCR / %（单像素改变） | — | 0.0001 | 99.6094 | 99.6094 |
| UACI / %（单像素改变） | — | ≈0 | 33.4595 | 33.4452 |
| 解密 PSNR / dB | — | ∞ | ∞ | ∞ |

密钥敏感性（组合方案，与正确解密结果比较）：x0+1e-12 → PSNR 8.65 dB、NPCR 99.60%；μ+1e-12 → PSNR 8.65 dB、NPCR 99.60%；错误 t=6 → PSNR 12.26 dB、NPCR 99.26%。

鲁棒性（对密文扰动后再解密，PSNR / dB）：噪声 σ=5 / σ=25、裁剪 1/4、JPEG Q=90 四种情形下，组合方案分别约为 20.77 / 10.36 / 14.67 / 8.62；Arnold 置乱分别为 34.14 / 20.38 / 11.16 / 24.50。

> 说明：加密要求无损信道；上述“鲁棒性”实验用于说明扩散强度与抗传输错误之间的权衡，并非算法错误。

## 6. 算法与密钥

- **Arnold 置乱**：`x'=(x+a·y) mod N`，`y'=(b·x+(a·b+1)·y) mod N`，迭代 t 次；逆变换为 `x=((a·b+1)·x'-a·y') mod N`，`y=(-b·x'+y') mod N`。要求图像为 N×N。
- **Logistic 扩散**：`x_{n+1}=μ·x_n(1-x_n)`，丢弃前 1000 项，量化 `k_i=floor(256·x_i)`；将图像按行展开为一维向量，做前向与后向加取模链：
  - 加密：`C_i=(P_i+K1_i+C_{i-1}) mod 256`；`B_i=(C_i+K2_i+B_{i+1}) mod 256`
  - 解密：`C_i=(B_i-K2_i-B_{i+1}) mod 256`；`P_i=(C_i-K1_i-C_{i-1}) mod 256`
- **默认密钥**：a=1，b=1，t=5；x0=0.372158，μ=3.999，discard=1000。
- 密钥空间：x0、μ、a、b、t、discard 共同构成约 2^128 量级的密钥空间（保守超过 2^100）。

## 7. 评价指标（`cipher/metrics.py`）

- `entropy(img)`：信息熵（bit），密文应接近 8；
- `chi2_uniform(img)`：直方图均匀性 χ²，显著性水平 0.05（自由度 255）临界值 293.25；
- `correlation(img, 'h'|'v'|'d'|'ad')`：相邻像素相关系数；
- `npcr(a, b)`、`uaci(a, b)`：差分攻击指标，理论值 99.61% / 33.46%；
- `psnr(a, b)`：峰值信噪比，正确解密应为 inf。

## 8. 已知限制与注意事项

1. Arnold 变换只支持正方形图像；非正方形请先预处理或只用 Logistic 模式。
2. 密文必须无损保存与传输（PNG 等）；JPEG 有损压缩、噪声、裁剪会因强扩散导致解密质量大幅下降。
3. 密钥参数必须完全一致；x0、μ 的极小变化都会导致解密失败，实际应用中应保证参数以足够精度保存与传输。
4. 本实现为课程实验用途，未做侧信道防护与恒定时间实现；速度测量与机器性能相关。
5. 样例 Lena 图像来自课程课件，仅用于教学实验；如需替换，把自己的正方形图像放到 `samples/` 并通过 `--input` 指定即可。

## 7. 说明

本仓库包含代码、测试、样例和实验结果；完整课程报告含个人信息，暂未放入仓库。
