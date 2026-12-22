"""Зураг сайжруулах (Photoshop-д нээлттэй эсвэл нэрлэсэн файл): эх файлд хүрэхгүй, ШИНЭ хуулбар үүсгэнэ.
Хийдэг зүйл: өнгө, контраст тэнцвэржүүлэх, бага зэрэг тодруулах (sharpen), чимээ багасгах, жижиг бол 2 дахин томруулах."""
import os
from pathlib import Path

IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp", ".gif")
WORDS_PS = ["photoshop", "фотошоп", "photshop", "fotoshop", "potoshop"]
WORDS_FIX = ["сайжруул", "saijruul", "saizhruul", "янзал", "yanzal", "засаа", "zasaa", "засаад", "zasaad", "тодруул",
             "todruul", "гоё болго", "goy bolgo", "goe bolgo", "сэргээ", "sergee", "enhance", "improve"]


def active_photoshop_file():
    """Photoshop-д нээлттэй баримтын зам (хадгалагдаагүй бол None)."""
    import win32com.client
    app = win32com.client.GetActiveObject("Photoshop.Application")
    if app.Documents.Count == 0:
        return None, None
    doc = app.ActiveDocument
    try:
        return str(doc.FullName), app
    except Exception:  # хадгалаагүй шинэ баримт
        return None, app


def enhance(src, logo=False):
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    src = Path(src)
    img = Image.open(src)
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA" if has_alpha else "RGB")
    alpha = img.getchannel("A") if has_alpha else None
    rgb = img.convert("RGB")
    steps = []
    if max(rgb.size) < 1200:
        f = 2 if max(rgb.size) >= 400 else 3
        rgb = rgb.resize((rgb.width * f, rgb.height * f), Image.LANCZOS)
        if alpha is not None:
            alpha = alpha.resize(rgb.size, Image.LANCZOS)
        steps.append(f"{f} дахин томруулсан ({rgb.width}×{rgb.height})")
    if not logo:
        rgb = rgb.filter(ImageFilter.MedianFilter(3))
        steps.append("чимээ багасгасан")
    rgb = ImageOps.autocontrast(rgb, cutoff=0.5)
    steps.append("контраст тэнцвэржүүлсэн")
    rgb = ImageEnhance.Color(rgb).enhance(1.15 if logo else 1.08)
    steps.append("өнгө тодруулсан")
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=2, percent=120 if logo else 80, threshold=2))
    steps.append("ирмэг тодруулсан")
    out = rgb
    if alpha is not None:
        out = rgb.convert("RGBA")
        out.putalpha(alpha)
    dst = src.with_name(f"{src.stem}_JARVIS.png")
    n = 2
    while dst.exists():
        dst = src.with_name(f"{src.stem}_JARVIS_{n}.png")
        n += 1
    out.save(dst)
    return str(dst), steps
