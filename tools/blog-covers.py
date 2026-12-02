# Blog kapak görselleri üretici.
# Kullanım (repo kökünde): python3 -I tools/blog-covers.py
# Kaynak fotoğraflar: content/blog-gorseller/<görsel>.webp (1376x768, yayına girmez)
# Çıktı: assets/blog/<görsel>.webp (1376x768), <görsel>-card.webp (800x450), <görsel>-og.jpg (1200x630)
# Yazı listesi ve başlıklar tools/build-pages.py içindeki POSTS ve content/blog/*.md dosyalarından okunur.
#
# Reklam yasağı notu: kapaklarda yalnızca yazının başlığı, konu etiketi ve büro logosu yer alır.
# Telefon, adres, "avukat", şehir adı veya çağrı ifadesi eklemeyin.
import ast, os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "blog-gorseller")
OUT = os.path.join(ROOT, "assets", "blog")
FONTS = os.path.join(ROOT, "tools", "fonts")
LOGO = os.path.join(ROOT, "assets", "logo-white-optimized.png")

PANEL = (18, 22, 25)        # koyu antrasit
CREAM = (241, 238, 231)
MIST = (201, 192, 174)
BRONZE = (173, 152, 112)
WATERMARK_SAFE = 0.87       # bazı kaynak fotoğrafların sağ alt köşesinde eski logo var; fotoğraf bu sınırın solundan alınır


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), max(8, round(size)))


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def tr_cap(s):
    s = s.strip()
    return (tr_upper(s[0]) + s[1:]) if s else s


def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def split_title(title):
    if ":" in title:
        main, sub = title.split(":", 1)
        return main.strip(), tr_cap(sub)
    if "? " in title:
        main, sub = title.split("? ", 1)
        return main.strip() + "?", tr_cap(sub)
    return title.strip(), ""


def photo_crop(src, w, h):
    """Kaynaktan (w/h oranında) eski filigranı dışarıda bırakan, ortaya en yakın kırpıntı."""
    sw, sh = src.size
    limit = sw * WATERMARK_SAFE
    ch = sh
    cw = ch * w / h
    if cw > limit:
        cw = limit; ch = cw * h / w
    x0 = min(max(sw / 2 - cw / 2, 0), limit - cw)
    y0 = (sh - ch) / 2
    im = src.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((w, h), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(0.88)
    return ImageEnhance.Brightness(im).enhance(0.9)


def render(src, W, H, cat, title, panel_ratio, with_sub=True):
    k = H / 630
    pw = round(W * panel_ratio)
    phw = W - pw
    canvas = Image.new("RGB", (W, H), PANEL)
    canvas.paste(photo_crop(src, phw, H), (0, 0))
    # fotoğrafın kenarında hafif gölge ve ince bronz ayraç
    fade = round(phw * 0.05)
    grad = Image.new("L", (fade, 1))
    grad.putdata([round(150 * (i / (fade - 1)) ** 2) for i in range(fade)])
    canvas.paste(Image.new("RGB", (fade, H), PANEL), (phw - fade, 0), grad.resize((fade, H)))
    d = ImageDraw.Draw(canvas)
    d.rectangle((phw, 0, phw + max(1, round(2 * k)) - 1, H), fill=(110, 98, 76))
    P = round(52 * k)
    x = phw + P
    tw = pw - 2 * P

    # üst etiket ve çizgi
    lab = font("satoshi-500", 14 * k)
    y = P
    label = "HUKUK NOTLARI  ·  " + tr_upper(cat)
    cx = x
    for ch in label:  # harf aralığı
        d.text((cx, y), ch, font=lab, fill=BRONZE)
        cx += d.textlength(ch, font=lab) + 2.2 * k
    y += round(14 * k) + round(20 * k)
    d.rectangle((x, y, x + round(44 * k), y + max(1, round(2 * k))), fill=BRONZE)
    y += round(34 * k)

    # logo (sol alt)
    logo = Image.open(LOGO).convert("RGBA")
    lh = round(96 * k)
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    ly = H - P - lh + round(10 * k)
    canvas.paste(logo, (x - round(10 * k), ly), logo)
    url = font("satoshi-500", 12.5 * k)
    ut = "KOZANOGLUHUKUK.COM"
    uw = sum(d.textlength(c, font=url) + 1.6 * k for c in ut)
    ux, uy = W - P - uw, ly + lh / 2 - 7 * k
    for c in ut:
        d.text((ux, uy), c, font=url, fill=MIST)
        ux += d.textlength(c, font=url) + 1.6 * k
    d.line((x, ly - round(16 * k), W - P, ly - round(16 * k)), fill=(52, 56, 58), width=max(1, round(k)))
    bottom = ly - round(40 * k)

    main, sub = split_title(title)
    if not with_sub:
        sub = ""
    # sığana kadar küçült
    for size in range(52, 25, -2):
        tf = font("cabinet-grotesk-500", size * k)
        sf = font("general-sans-400", max(15, size * 0.42) * k)
        tl = wrap(d, main, tf, tw)
        sl = wrap(d, sub, sf, tw) if sub else []
        lh_t = round(size * k * 1.06)
        lh_s = round(max(15, size * 0.42) * k * 1.4)
        need = len(tl) * lh_t + (round(18 * k) + len(sl) * lh_s if sl else 0)
        if need <= bottom - y and len(tl) <= 5 and len(sl) <= 3:
            break
    for line in tl:
        d.text((x, y), line, font=tf, fill=CREAM)
        y += lh_t
    if sl:
        y += round(18 * k)
        for line in sl:
            d.text((x, y), line, font=sf, fill=MIST)
            y += lh_s
    return canvas


def posts():
    src = open(os.path.join(ROOT, "tools", "build-pages.py"), encoding="utf-8").read()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "POSTS":
            return [tuple(ast.literal_eval(e) for e in p.elts[1:4]) for p in node.value.elts]
    raise SystemExit("POSTS bulunamadı")


def title_of(md_path):
    with open(md_path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("# "):
                return line[2:].strip()
    raise SystemExit(md_path + ": başlık yok")


def build(img, cat, title, out_dir):
    src = Image.open(os.path.join(SRC, img + ".webp")).convert("RGB")
    render(src, 1376, 768, cat, title, 0.42).save(os.path.join(out_dir, img + ".webp"), quality=84, method=6)
    render(src, 800, 450, cat, title, 0.46, with_sub=False).save(os.path.join(out_dir, img + "-card.webp"), quality=82, method=6)
    render(src, 1200, 630, cat, title, 0.42).save(os.path.join(out_dir, img + "-og.jpg"), quality=86, optimize=True, progressive=True)


if __name__ == "__main__":
    only = set(sys.argv[1:])
    n = 0
    for md, cat, img in posts():
        if only and img not in only:
            continue
        build(img, cat, title_of(os.path.join(ROOT, "content", "blog", md)), OUT); n += 1
    # 1 Aralık sonrasına ertelenen yazı (yayına girmez)
    ert = os.path.join(ROOT, "content", "ertelenen")
    if os.path.exists(os.path.join(ert, "bosanma-ev.md")) and (not only or "blog-bosanma-ev" in only):
        build("blog-bosanma-ev", "Aile", title_of(os.path.join(ert, "bosanma-ev.md")), ert); n += 1
    print(n, "kapak üretildi")
