#!/usr/bin/env python3
"""命令行入口：对单张图像执行加密或解密。

示例：
    python encrypt.py encrypt --input samples/lena.png --output results/cipher.png --scheme combined
    python encrypt.py decrypt --input results/cipher.png --output results/decrypted.png --scheme combined
    python encrypt.py encrypt --input samples/lena.png --output results/cipher_arnold.png --scheme arnold --a 1 --b 1 --t 5
    python encrypt.py encrypt --input samples/lena.png --output results/cipher_logistic.png --scheme logistic --x0 0.372158 --mu 3.999
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from cipher import (
    arnold_decrypt,
    arnold_encrypt,
    combined_decrypt,
    combined_encrypt,
    logistic_decrypt,
    logistic_encrypt,
    psnr,
)


def parse_args():
    ap = argparse.ArgumentParser(description="Arnold + Logistic 图像加密/解密")
    ap.add_argument("mode", choices=["encrypt", "decrypt"], help="加密还是解密")
    ap.add_argument("--input", required=True, help="输入图像路径（png/jpg/bmp 等）")
    ap.add_argument("--output", required=True, help="输出图像路径")
    ap.add_argument("--scheme", choices=["arnold", "logistic", "combined"], default="combined",
                    help="arnold=仅置乱；logistic=仅扩散；combined=两级（默认）")
    # Arnold 参数
    ap.add_argument("--a", type=int, default=1, help="Arnold 参数 a（默认 1）")
    ap.add_argument("--b", type=int, default=1, help="Arnold 参数 b（默认 1）")
    ap.add_argument("--t", type=int, default=5, help="Arnold 迭代次数（默认 5）")
    # Logistic 参数
    ap.add_argument("--x0", type=float, default=0.372158, help="Logistic 初值 x0（默认 0.372158）")
    ap.add_argument("--mu", type=float, default=3.999, help="Logistic 参数 mu（默认 3.999）")
    ap.add_argument("--discard", type=int, default=1000, help="丢弃的暂态项数（默认 1000）")
    return ap.parse_args()


def main():
    args = parse_args()
    img = np.array(Image.open(args.input).convert("RGB"))
    if args.scheme in ("arnold", "combined") and img.shape[0] != img.shape[1]:
        raise SystemExit(
            f"当前图像为 {img.shape[0]}x{img.shape[1]}，Arnold 猫映射要求正方形；"
            "请先裁剪/缩放到 N×N，或改用 --scheme logistic。"
        )

    def enc(im):
        if args.scheme == "arnold":
            return arnold_encrypt(im, a=args.a, b=args.b, iterations=args.t)
        if args.scheme == "logistic":
            return logistic_encrypt(im, x0=args.x0, mu=args.mu, discard=args.discard)
        return combined_encrypt(
            im,
            arnold={"a": args.a, "b": args.b, "iterations": args.t},
            logistic={"x0": args.x0, "mu": args.mu, "discard": args.discard},
        )

    def dec(im):
        if args.scheme == "arnold":
            return arnold_decrypt(im, a=args.a, b=args.b, iterations=args.t)
        if args.scheme == "logistic":
            return logistic_decrypt(im, x0=args.x0, mu=args.mu, discard=args.discard)
        return combined_decrypt(
            im,
            arnold={"a": args.a, "b": args.b, "iterations": args.t},
            logistic={"x0": args.x0, "mu": args.mu, "discard": args.discard},
        )

    out = enc(img) if args.mode == "encrypt" else dec(img)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(out_path)
    print(f"{args.mode} 完成：{args.scheme}，输入 {img.shape[1]}x{img.shape[0]}，输出 -> {out_path}")

    # 加密后立即用同一密钥解密自检，确保可逆
    if args.mode == "encrypt":
        back = dec(out)
        val = psnr(img, back)
        ok = np.array_equal(img, back)
        print(f"可逆性自检：{'通过' if ok else '失败'}（PSNR = {val if np.isfinite(val) else 'inf'} dB）")


if __name__ == "__main__":
    main()
