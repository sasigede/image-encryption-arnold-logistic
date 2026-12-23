"""图像加密常用评价指标：熵、χ²、相关性、NPCR/UACI、PSNR。"""
from __future__ import annotations

import numpy as np


def to_gray(img) -> np.ndarray:
    """将 RGB 图像转为灰度图；灰度图原样返回。"""
    img = np.asarray(img)
    if img.ndim == 2:
        return img.astype(np.float64)
    r, g, b = img[..., 0].astype(np.float64), img[..., 1].astype(np.float64), img[..., 2].astype(np.float64)
    return 0.299 * r + 0.587 * g + 0.114 * b


def entropy(img) -> float:
    """信息熵 H = -sum(p_i * log2(p_i))，单位为 bit。"""
    arr = np.asarray(img)
    hist = np.bincount(arr.ravel(), minlength=256).astype(np.float64)
    p = hist[hist > 0] / arr.size
    return float(-(p * np.log2(p)).sum())


def chi2_uniform(img) -> float:
    """直方图均匀性 χ² 统计量；值越小越接近均匀分布。"""
    arr = np.asarray(img)
    hist = np.bincount(arr.ravel(), minlength=256).astype(np.float64)
    expected = arr.size / 256.0
    return float(((hist - expected) ** 2 / expected).sum())


def correlation(img, direction: str = "h") -> float:
    """相邻像素相关系数，direction ∈ {h, v, d, ad}。"""
    gray = to_gray(img)
    if direction == "h":
        u, v = gray[:, :-1], gray[:, 1:]
    elif direction == "v":
        u, v = gray[:-1, :], gray[1:, :]
    elif direction == "d":
        u, v = gray[:-1, :-1], gray[1:, 1:]
    elif direction == "ad":
        u, v = gray[:-1, 1:], gray[1:, :-1]
    else:
        raise ValueError("direction 只能是 h/v/d/ad")
    u = u.ravel().astype(np.float64)
    v = v.ravel().astype(np.float64)
    su, sv = u.std(), v.std()
    if su == 0 or sv == 0:
        return 0.0
    return float(((u - u.mean()) * (v - v.mean())).mean() / (su * sv))


def npcr(img1, img2) -> float:
    """像素变化率 NPCR（%）。"""
    a1, a2 = np.asarray(img1), np.asarray(img2)
    return float(100.0 * np.mean(a1 != a2))


def uaci(img1, img2) -> float:
    """归一化平均变化强度 UACI（%）。"""
    a1 = np.asarray(img1).astype(np.int64)
    a2 = np.asarray(img2).astype(np.int64)
    return float(100.0 * np.mean(np.abs(a1 - a2)) / 255.0)


def psnr(img1, img2) -> float:
    """峰值信噪比（dB）；两图完全相同时返回 inf。"""
    a1 = np.asarray(img1).astype(np.float64)
    a2 = np.asarray(img2).astype(np.float64)
    mse = np.mean((a1 - a2) ** 2)
    if mse == 0:
        return float("inf")
    return float(10.0 * np.log10(255.0 ** 2 / mse))
