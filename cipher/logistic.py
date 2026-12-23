"""基于 Logistic 混沌映射的图像扩散算法（前向/后向“加取模”链扩散）。

Logistic 映射：
    x_{n+1} = mu * x_n * (1 - x_n),  x_0 ∈ (0,1), mu ∈ (3.57, 4]
初值 x_0 与参数 mu 作为密钥；序列前 discard 项用于消除暂态。

扩散分两遍（与课件“扩散算法”一致，采用加取模运算）：
    前向：C_i = (P_i + K1_i + C_{i-1}) mod 256,  C_{-1} = 0
    后向：B_i = (C_i + K2_i + B_{i+1}) mod 256,  B_{N} = 0
其中 P 为按行展开的一维像素向量，K1、K2 为量化为 0~255 的混沌序列段。
前向使单个明文字节的变化影响其后的所有密文字节，后向再影响其前的所有字节，
两遍后任一明文像素的改变都会扩散到整幅密文，从而抵抗差分攻击。
解密为上述两式的逆运算：
    C_i = (B_i - K2_i - B_{i+1}) mod 256
    P_i = (C_i - K1_i - C_{i-1}) mod 256
"""
from __future__ import annotations

import numpy as np


def logistic_sequence(x0: float, mu: float, length: int, discard: int = 1000) -> np.ndarray:
    """生成长度为 length 的 Logistic 混沌序列（已丢弃前 discard 项）。"""
    if not (0.0 < x0 < 1.0):
        raise ValueError("初值 x0 必须位于 (0,1) 区间")
    if not (3.57 < mu <= 4.0):
        raise ValueError("参数 mu 建议位于 (3.57, 4.0] 区间，以保证混沌特性")
    if length <= 0:
        raise ValueError("序列长度必须为正整数")
    x = float(x0)
    for _ in range(discard):
        x = mu * x * (1.0 - x)
    seq = np.empty(length, dtype=np.float64)
    for i in range(length):
        x = mu * x * (1.0 - x)
        seq[i] = x
    return seq


def _two_keystreams(total: int, x0: float, mu: float, discard: int = 1000):
    """生成前向/后向两段 0~255 的字节序列，共 2*total 个。"""
    seq = logistic_sequence(x0, mu, 2 * total, discard)
    k = np.floor(seq * 256.0).astype(np.uint8)
    return k[:total], k[total:]


def logistic_encrypt(img, x0: float = 0.372158, mu: float = 3.999, discard: int = 1000):
    """扩散加密：前向加取模链 + 后向加取模链（uint8 运算自动按 256 取模）。"""
    img = np.asarray(img, dtype=np.uint8)
    shape = img.shape
    p = img.ravel()
    k1, k2 = _two_keystreams(p.size, x0, mu, discard)
    # 前向：C_i = P_i + K1_i + C_{i-1}  (mod 256)
    c = np.add.accumulate(p + k1, dtype=np.uint8)
    # 后向：B_i = C_i + K2_i + B_{i+1}  (mod 256)
    b = np.add.accumulate((c + k2)[::-1], dtype=np.uint8)[::-1]
    return b.astype(np.uint8).reshape(shape)


def logistic_decrypt(cipher, x0: float = 0.372158, mu: float = 3.999, discard: int = 1000):
    """扩散解密：先逆后向链，再逆前向链。"""
    cipher = np.asarray(cipher, dtype=np.uint8)
    shape = cipher.shape
    b = cipher.ravel()
    k1, k2 = _two_keystreams(b.size, x0, mu, discard)
    # 逆后向：C_i = B_i - K2_i - B_{i+1}  (mod 256)
    next_b = np.concatenate((b[1:], np.zeros(1, dtype=np.uint8)))
    c = b - k2 - next_b
    # 逆前向：P_i = C_i - K1_i - C_{i-1}  (mod 256)
    prev_c = np.concatenate((np.zeros(1, dtype=np.uint8), c[:-1]))
    p = c - k1 - prev_c
    return p.reshape(shape)

