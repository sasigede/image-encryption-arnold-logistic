"""Arnold 猫映射（Arnold cat map）图像置乱算法。

映射公式（模 N，N 为图像边长）：
    x' = (x + a*y) mod N
    y' = (b*x + (a*b + 1)*y) mod N
其逆映射：
    x = ((a*b + 1)*x' - a*y') mod N
    y = (-b*x' + y') mod N
"""
from __future__ import annotations

import numpy as np


def _grid(n: int):
    """返回 (xs, ys) 两个 n×n 的坐标网格。"""
    ys, xs = np.mgrid[0:n, 0:n]
    return xs.astype(np.int64), ys.astype(np.int64)


def _forward(x, y, a, b, n):
    return (x + a * y) % n, (b * x + (a * b + 1) * y) % n


def _inverse(x, y, a, b, n):
    return ((a * b + 1) * x - a * y) % n, (-b * x + y) % n


def _check(img, a, b, iterations):
    if img.ndim not in (2, 3):
        raise ValueError("图像必须是二维灰度图或三维彩色图")
    if img.shape[0] != img.shape[1]:
        raise ValueError(
            "Arnold 猫映射要求正方形图像；请先将图像裁剪或缩放为 N×N（例如 512×512）"
        )
    if not isinstance(iterations, int) or iterations < 1:
        raise ValueError("迭代次数 iterations 必须是正整数")
    if a < 0 or b < 0:
        raise ValueError("参数 a、b 必须为非负整数")


def arnold_encrypt(img, a: int = 1, b: int = 1, iterations: int = 5):
    """对正方形图像做 iterations 次 Arnold 变换（加密/置乱）。"""
    img = np.asarray(img)
    _check(img, a, b, iterations)
    n = img.shape[0]
    xs, ys = _grid(n)
    x, y = xs.copy(), ys.copy()
    for _ in range(iterations):
        x, y = _forward(x, y, a, b, n)
    out = np.empty_like(img)
    # 原位置 (xs, ys) 的像素被移动到 (x, y)
    out[y, x] = img[ys, xs]
    return out


def arnold_decrypt(cipher, a: int = 1, b: int = 1, iterations: int = 5):
    """Arnold 逆变换：还原被置乱的像素位置（解密）。"""
    cipher = np.asarray(cipher)
    _check(cipher, a, b, iterations)
    n = cipher.shape[0]
    xs, ys = _grid(n)
    x, y = xs.copy(), ys.copy()
    for _ in range(iterations):
        x, y = _inverse(x, y, a, b, n)
    out = np.empty_like(cipher)
    # 密文位置 (xs, ys) 的像素来自原位置 (x, y)
    out[y, x] = cipher[ys, xs]
    return out
