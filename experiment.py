#!/usr/bin/env python3
"""运行全部实验：正确性、效率、统计特性、差分攻击、密钥敏感性、鲁棒性，并生成论文用图。

用法：
    python experiment.py
输出：
    results/metrics.json      全部实验数据
    results/fig_*.png         论文插图
    results/cipher_*.png      密文图像
    results/decrypted_*.png   解密图像
"""
from __future__ import annotations

import io
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon
from PIL import Image

from cipher import (
    arnold_decrypt,
    arnold_encrypt,
    combined_decrypt,
    combined_encrypt,
    correlation,
    chi2_uniform,
    entropy,
    logistic_decrypt,
    logistic_encrypt,
    npcr,
    psnr,
    to_gray,
    uaci,
)

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"
RES.mkdir(exist_ok=True)
SAMPLE = ROOT / "samples" / "lena.png"

ARN = {"a": 1, "b": 1, "iterations": 5}
LOG = {"x0": 0.372158, "mu": 3.999, "discard": 1000}

plt.rcParams.update({
    "font.sans-serif": ["SimHei", "Microsoft YaHei", "SimSun"],
    "axes.unicode_minus": False,
    "font.size": 10.5,
})


def load_image():
    return np.array(Image.open(SAMPLE).convert("RGB"))


def gray8(img):
    return np.clip(np.round(to_gray(img)), 0, 255).astype(np.uint8)


def time_ms(fn, *args, repeat=10):
    fn(*args)  # 预热
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn(*args)
        times.append((time.perf_counter() - t0) * 1000.0)
    return float(np.mean(times))


# ---------------------------------------------------------------- 图
def draw_box(ax, x, y, w, h, text, fc="#eaf2fb", edge="#1f4e79", fs=10.5):
    patch = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.3, edgecolor=edge, facecolor=fc,
    )
    ax.add_patch(patch)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color="#1a1a1a")


def draw_arrow(ax, x1, y1, x2, y2, text=None, color="#333333"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color=color))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, text, ha="center", fontsize=9, color=color)


def fig_principle(path):
    fig, ax = plt.subplots(figsize=(8.6, 4.1))
    ax.set_xlim(0, 8.6)
    ax.set_ylim(0, 4.35)
    ax.axis("off")
    xs = [1.0, 3.0, 5.0, 7.0]
    w, h = 1.75, 0.78
    row1 = [
        "原始图像\nP (H×W×3)",
        "Arnold 置乱\n(a, b, t)",
        "Logistic 扩散\n(x0, μ)",
        "密文图像\nC",
    ]
    row2 = [
        "密文图像\nC",
        "Logistic 逆扩散",
        "Arnold 逆置乱",
        "解密图像\nP′",
    ]
    for x, t in zip(xs, row1):
        draw_box(ax, x, 2.55, w, h, t, fc="#eaf2fb", fs=12)
    for x, t in zip(xs, row2):
        draw_box(ax, x, 0.95, w, h, t, fc="#fff3e6", edge="#c55a11", fs=12)
    for i in range(3):
        draw_arrow(ax, xs[i] + w / 2, 2.55, xs[i + 1] - w / 2, 2.55)
        draw_arrow(ax, xs[i] + w / 2, 0.95, xs[i + 1] - w / 2, 0.95)
    ax.text(xs[1], 3.55, "密钥 K1 = (a, b, t)", ha="center", fontsize=11, color="#1f4e79")
    ax.annotate("", xy=(xs[1], 2.96), xytext=(xs[1], 3.42),
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#1f4e79", linestyle="--"))
    ax.text(xs[2], 3.55, "密钥 K2 = (x0, μ)", ha="center", fontsize=11, color="#1f4e79")
    ax.annotate("", xy=(xs[2], 2.96), xytext=(xs[2], 3.42),
                arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#1f4e79", linestyle="--"))
    ax.text(0.15, 4.05, "加密（发送方）", fontsize=13.5, fontweight="bold", color="#1f4e79")
    ax.text(0.15, 1.82, "解密（接收方）", fontsize=13.5, fontweight="bold", color="#c55a11")
    ax.text(4.3, 0.22,
            "攻击与分析：直方图/chi2 统计、相邻像素相关性、差分攻击（NPCR/UACI）、密钥敏感性、噪声与裁剪鲁棒性",
            ha="center", fontsize=9, color="#555555")
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_flow(path):
    fig, ax = plt.subplots(figsize=(7.0, 7.8))
    ax.set_xlim(0, 7.0)
    ax.set_ylim(0, 7.9)
    ax.axis("off")

    enc_x, dec_x = 1.8, 5.2
    w = 3.05

    def step(cx, y, text, fc="#eaf2fb", edge="#1f4e79", fs=9.0):
        draw_box(ax, cx, y, w, 0.5, text, fc=fc, edge=edge, fs=fs)

    enc = [
        (7.35, "开始"),
        (6.65, "输入明文图像 P 与密钥 (a,b,t,x0,μ)"),
        (5.80, "图像为 N×N 正方形？"),
        (4.75, "Arnold 置乱 t 次"),
        (3.95, "生成 Logistic 序列（丢弃前 1000 项）\n并量化为 0~255 字节序列"),
        (3.10, "前向加取模扩散\nC_i=(P_i+K1_i+C_(i-1)) mod 256"),
        (2.25, "后向加取模扩散\nB_i=(C_i+K2_i+B_(i+1)) mod 256"),
        (1.50, "输出密文图像 C 并保存"),
        (0.75, "结束"),
    ]
    dec = [
        (7.35, "开始"),
        (6.65, "输入密文图像 C 与同一组密钥"),
        (5.80, "生成相同的 Logistic 序列并量化"),
        (4.95, "后向逆扩散\nC_i=(B_i-K2_i-B_(i+1)) mod 256"),
        (4.10, "前向逆扩散\nP_i=(C_i-K1_i-C_(i-1)) mod 256"),
        (3.25, "Arnold 逆变换 t 次"),
        (2.40, "输出解密图像 P′"),
        (1.55, "结束"),
    ]
    for y, t in enc:
        if "正方形" not in t:
            step(enc_x, y, t)
    for y, t in dec:
        step(dec_x, y, t, fc="#fff3e6", edge="#c55a11")

    cy = 5.80
    diamond = Polygon(
        [(enc_x, cy + 0.42), (enc_x + 1.35, cy), (enc_x, cy - 0.42), (enc_x - 1.35, cy)],
        closed=True, facecolor="#fffbe6", edgecolor="#b8860b", linewidth=1.3,
    )
    ax.add_patch(diamond)
    ax.text(enc_x, cy, "图像为 N×N 正方形？", ha="center", va="center", fontsize=9.0)

    enc_y = [p[0] for p in enc]
    for i in range(len(enc_y) - 1):
        y1, y2 = enc_y[i], enc_y[i + 1]
        top = y1 - (0.42 if i == 2 else 0.25)
        bot = y2 + (0.42 if i + 1 == 2 else 0.25)
        draw_arrow(ax, enc_x, top, enc_x, bot)
    ax.text(enc_x + 0.1, 5.35, "是", fontsize=9.5, color="#333333")

    dec_y = [p[0] for p in dec]
    for i in range(len(dec_y) - 1):
        draw_arrow(ax, dec_x, dec_y[i] - 0.25, dec_x, dec_y[i + 1] + 0.25)

    ax.text(enc_x, 7.75, "加密流程", ha="center", fontsize=13, fontweight="bold", color="#1f4e79")
    ax.text(dec_x, 7.75, "解密流程", ha="center", fontsize=13, fontweight="bold", color="#c55a11")
    ax.text(0.12, 0.2, "注：图像不是 N×N 正方形时，提示先裁剪或缩放到 N×N 后重试。",
            fontsize=8.2, color="#555555")
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)



def fig_result(img, cipher, dec, path):
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.0))
    items = [(img, "（a）原始图像"), (cipher, "（b）密文图像"), (dec, "（c）解密图像")]
    for ax, (im, title) in zip(axes, items):
        ax.imshow(im)
        ax.set_title(title, fontsize=12)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_hist(img, cipher, path, chi_p, chi_c):
    gp, gc = img[..., 0], cipher[..., 0]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    axes[0].hist(gp.ravel(), bins=256, range=(0, 256), color="#4c72b0")
    axes[0].set_title(f"（a）明文 R 通道直方图  χ2 = {chi_p:.0f}", fontsize=11.5)
    axes[0].set_xlabel("灰度值")
    axes[0].set_ylabel("像素数")
    axes[1].hist(gc.ravel(), bins=256, range=(0, 256), color="#dd8452")
    axes[1].set_title(f"（b）密文 R 通道直方图  χ2 = {chi_c:.0f}", fontsize=11.5)
    axes[1].set_xlabel("灰度值")
    axes[1].set_ylabel("像素数")
    for ax in axes:
        ax.set_xlim(0, 255)
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_corr(img, cipher, path, r_p, r_c):
    gp, gc = gray8(img), gray8(cipher)
    rng = np.random.default_rng(7)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, g, r, title, color in [
        (axes[0], gp, r_p, f"（a）明文水平方向 r = {r_p:.4f}", "#4c72b0"),
        (axes[1], gc, r_c, f"（b）密文水平方向 r = {r_c:.4f}", "#dd8452"),
    ]:
        u, v = g[:, :-1].ravel(), g[:, 1:].ravel()
        idx = rng.choice(u.size, size=min(6000, u.size), replace=False)
        ax.scatter(u[idx], v[idx], s=2.0, alpha=0.35, color=color)
        ax.set_xlim(0, 255)
        ax.set_ylim(0, 255)
        ax.set_xlabel("像素值 P(x, y)")
        ax.set_ylabel("相邻像素值 P(x+1, y)")
        ax.set_title(title, fontsize=11.5)
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_compare(schemes, path):
    names = list(schemes.keys())
    npcr_v = [schemes[n]["npcr_pct"] for n in names]
    uaci_v = [schemes[n]["uaci_pct"] for n in names]
    labels = ["Arnold 置乱", "Logistic 扩散", "Arnold+Logistic"]
    colors = ["#8fbcd4", "#f4a261", "#2a6f97"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, vals, title, ymax in [
        (axes[0], npcr_v, "（a）NPCR（%），理论值 99.61%", 110),
        (axes[1], uaci_v, "（b）UACI（%），理论值 33.46%", 45),
    ]:
        bars = ax.bar(labels, vals, color=colors, width=0.55)
        ax.set_title(title, fontsize=11.5)
        ax.set_ylim(0, ymax)
        ax.set_ylabel("%")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + ymax * 0.015, f"{v:.2f}", ha="center", fontsize=9.5)
        ax.tick_params(axis="x", labelsize=9.5)
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_robust(robust_images, path):
    items = list(robust_images.items())
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 8.2))
    for ax, (title, (im, pv)) in zip(axes.ravel(), items):
        ax.imshow(im)
        ax.set_title(f"{title}\nPSNR = {pv:.2f} dB", fontsize=11)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 实验
def main():
    img = load_image()
    H, W, C = img.shape
    gray_plain = gray8(img)
    def ent_rgb(im):
        if im.ndim == 3:
            return float(np.mean([entropy(im[..., c]) for c in range(im.shape[2])]))
        return entropy(im)

    def chi_rgb(im):
        if im.ndim == 3:
            return float(np.mean([chi2_uniform(im[..., c]) for c in range(im.shape[2])]))
        return chi2_uniform(im)

    result = {
        "image": {
            "file": "samples/lena.png", "height": H, "width": W, "channels": C,
            "params_arnold": ARN, "params_logistic": LOG,
        },
        "plain": {
            "entropy_rgb": ent_rgb(img),
            "chi2_rgb": chi_rgb(img),
            "corr_gray": {d: correlation(gray_plain, d) for d in ("h", "v", "d", "ad")},
        },
        "schemes": {},
    }

    schemes = {
        "arnold": {
            "enc": lambda im: arnold_encrypt(im, **ARN),
            "dec": lambda im: arnold_decrypt(im, **ARN),
            "label": "Arnold 置乱",
        },
        "logistic": {
            "enc": lambda im: logistic_encrypt(im, **LOG),
            "dec": lambda im: logistic_decrypt(im, **LOG),
            "label": "Logistic 扩散",
        },
        "combined": {
            "enc": lambda im: combined_encrypt(im, ARN, LOG),
            "dec": lambda im: combined_decrypt(im, ARN, LOG),
            "label": "Arnold+Logistic",
        },
    }

    ciphers, decrypted = {}, {}
    for key, s in schemes.items():
        cipher = s["enc"](img)
        back = s["dec"](cipher)
        assert np.array_equal(back, img), f"{key} 加解密不可逆"
        ciphers[key], decrypted[key] = cipher, back
        gray_c = gray8(cipher)

        # 单像素差分（改变 (0,0,0) 一个灰度级）
        changed = img.copy()
        changed[0, 0, 0] = (int(changed[0, 0, 0]) + 1) % 256
        cipher2 = s["enc"](changed)

        result["schemes"][key] = {
            "label": s["label"],
            "encrypt_ms": time_ms(s["enc"], img),
            "decrypt_ms": time_ms(s["dec"], cipher),
            "entropy_cipher_rgb": ent_rgb(cipher),
            "chi2_cipher_rgb": chi_rgb(cipher),
            "corr_cipher_gray": {d: correlation(cipher, d) for d in ("h", "v", "d", "ad")},
            "npcr_pct": npcr(cipher, cipher2),
            "uaci_pct": uaci(cipher, cipher2),
            "psnr_decrypt_db": psnr(img, back),
        }

    # 保存样例输出
    for key in ("arnold", "logistic", "combined"):
        Image.fromarray(ciphers[key]).save(RES / f"cipher_{key}.png")
        Image.fromarray(decrypted[key]).save(RES / f"decrypted_{key}.png")

    # 密钥敏感性（基于 combined）
    cipher = ciphers["combined"]
    base = decrypted["combined"]
    ks = {}
    wrong_cases = {
        "x0+1e-12": combined_decrypt(cipher, ARN, {**LOG, "x0": LOG["x0"] + 1e-12}),
        "mu+1e-12": combined_decrypt(cipher, ARN, {**LOG, "mu": LOG["mu"] + 1e-12}),
        "t=6": combined_decrypt(cipher, {**ARN, "iterations": 6}, LOG),
    }
    for name, im in wrong_cases.items():
        ks[name] = {
            "psnr_vs_correct_db": psnr(base, im),
            "npcr_vs_correct_pct": npcr(base, im),
        }
    result["key_sensitivity"] = ks

    # 鲁棒性：对密文加噪声 / 裁剪 / JPEG 压缩后再解密
    rng = np.random.default_rng(42)

    def add_gauss(im, sigma):
        noisy = im.astype(np.float64) + rng.normal(0, sigma, im.shape)
        return np.clip(np.round(noisy), 0, 255).astype(np.uint8)

    def crop(im):
        out = im.copy()
        out[: H // 4, :, :] = 0
        return out

    def jpeg(im, q=90):
        buf = io.BytesIO()
        Image.fromarray(im).save(buf, format="JPEG", quality=q)
        return np.array(Image.open(io.BytesIO(buf.getvalue())).convert("RGB"))

    robust = {}
    for key, s in schemes.items():
        c = ciphers[key]
        entry = {}
        for name, degraded in {
            "noise_sigma5": add_gauss(c, 5),
            "noise_sigma25": add_gauss(c, 25),
            "crop_quarter": crop(c),
            "jpeg_q90": jpeg(c),
        }.items():
            entry[name] = psnr(img, s["dec"](degraded))
        robust[key] = entry
    result["robustness_psnr_db"] = robust

    # 鲁棒性示意图（combined + 高斯噪声 5 / 25、裁剪 1/4、JPEG Q=90）
    robust_images = {
        "高斯噪声 σ=5": (combined_decrypt(add_gauss(ciphers["combined"], 5), ARN, LOG), robust["combined"]["noise_sigma5"]),
        "高斯噪声 σ=25": (combined_decrypt(add_gauss(ciphers["combined"], 25), ARN, LOG), robust["combined"]["noise_sigma25"]),
        "裁剪 1/4": (combined_decrypt(crop(ciphers["combined"]), ARN, LOG), robust["combined"]["crop_quarter"]),
        "JPEG 压缩 Q=90": (combined_decrypt(jpeg(ciphers["combined"]), ARN, LOG), robust["combined"]["jpeg_q90"]),
    }

    # 图
    fig_principle(RES / "fig1_principle.png")
    fig_flow(RES / "fig2_flow.png")
    fig_result(img, ciphers["combined"], decrypted["combined"], RES / "fig3_result.png")
    fig_hist(img, ciphers["combined"], RES / "fig4_hist.png",
             chi2_uniform(img[..., 0]), chi2_uniform(ciphers["combined"][..., 0]))
    fig_corr(img, ciphers["combined"], RES / "fig5_corr.png",
             result["plain"]["corr_gray"]["h"], result["schemes"]["combined"]["corr_cipher_gray"]["h"])
    fig_compare(result["schemes"], RES / "fig6_compare.png")
    fig_robust(robust_images, RES / "fig7_robust.png")

    with open(RES / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()




