"""两级图像加密方案：Arnold 置乱 + Logistic 混沌扩散。"""
from __future__ import annotations

from .arnold import arnold_decrypt, arnold_encrypt
from .logistic import logistic_decrypt, logistic_encrypt

# 默认密钥参数
DEFAULT_ARNOLD = {"a": 1, "b": 1, "iterations": 5}
DEFAULT_LOGISTIC = {"x0": 0.372158, "mu": 3.999, "discard": 1000}


def combined_encrypt(img, arnold: dict | None = None, logistic: dict | None = None):
    """先 Arnold 置乱，再 Logistic 扩散。"""
    arnold = arnold or DEFAULT_ARNOLD
    logistic = logistic or DEFAULT_LOGISTIC
    scrambled = arnold_encrypt(
        img, a=arnold["a"], b=arnold["b"], iterations=arnold["iterations"]
    )
    return logistic_encrypt(
        scrambled,
        x0=logistic["x0"],
        mu=logistic["mu"],
        discard=logistic["discard"],
    )


def combined_decrypt(cipher, arnold: dict | None = None, logistic: dict | None = None):
    """逆过程：先 Logistic 逆扩散，再 Arnold 逆置乱。"""
    arnold = arnold or DEFAULT_ARNOLD
    logistic = logistic or DEFAULT_LOGISTIC
    diffused = logistic_decrypt(
        cipher,
        x0=logistic["x0"],
        mu=logistic["mu"],
        discard=logistic["discard"],
    )
    return arnold_decrypt(
        diffused, a=arnold["a"], b=arnold["b"], iterations=arnold["iterations"]
    )
