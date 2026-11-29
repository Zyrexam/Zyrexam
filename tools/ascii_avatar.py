"""Convert an avatar portrait into Neofetch-compatible ASCII art."""
from collections import deque
import sys
from PIL import Image, ImageEnhance

CHARS = "@%#*+=-:. "  # dense to sparse


def flood_bg(img, tol=40):
    """Mark border-connected pixels close to the corner colour as background.

    shortcut: flat backgrounds only; a busy photo needs real segmentation.
    """
    rgb = img.convert("RGB")
    w, h = rgb.size
    px = rgb.load()
    bg = [[False] * h for _ in range(w)]
    q = deque()

    corners = [px[x, y] for x in (0, w - 1) for y in (0, h - 1)]
    br, bgc, bb = (sum(c[i] for c in corners) / len(corners) for i in range(3))

    def is_bg(r, g, b):
        return (r - br) ** 2 + (g - bgc) ** 2 + (b - bb) ** 2 < tol * tol

    for x in range(w):
        for y in (0, h - 1):
            if is_bg(*px[x, y]) and not bg[x][y]:
                bg[x][y] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(*px[x, y]) and not bg[x][y]:
                bg[x][y] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[nx][ny] and is_bg(*px[nx, ny]):
                bg[nx][ny] = True
                q.append((nx, ny))
    return bg


def render(path, rows=27, max_cols=46, gain=0.64, contrast=1.05, cols=None):
    """Render an image file into aspect-corrected ASCII art lines."""
    img = Image.open(path)
    w, h = img.size
    bg = flood_bg(img)

    xs = [x for x in range(w) for y in range(h) if not bg[x][y]]
    ys = [y for x in range(w) for y in range(h) if not bg[x][y]]
    if not xs:
        return ""
    x0, x1 = max(0, min(xs) - 2), min(w, max(xs) + 3)
    y0, y1 = max(0, min(ys) - 2), min(h, max(ys) + 3)

    bw, bh = x1 - x0, y1 - y0
    # 13px monospace glyphs are ~7.9px wide and 15px tall
    cols = cols or min(max_cols, round((rows * 15 / 7.9) * (bw / bh)))

    mask = Image.new("L", (w, h), 255)
    mpx = mask.load()
    for x in range(w):
        for y in range(h):
            if bg[x][y]:
                mpx[x, y] = 0

    gray_fit = img.convert("L").crop((x0, y0, x1, y1)).resize((cols, rows), Image.LANCZOS)
    if contrast != 1.0:
        gray_fit = ImageEnhance.Contrast(gray_fit).enhance(contrast)
    mask_fit = mask.crop((x0, y0, x1, y1)).resize((cols, rows), Image.LANCZOS)

    n = len(CHARS) - 1
    gp = gray_fit.load()
    mp = mask_fit.load()
    lines = []
    for y in range(rows):
        row = []
        for x in range(cols):
            if mp[x, y] < 128:
                row.append(" ")
            else:
                v = gp[x, y] / 255 * gain
                row.append(CHARS[min(n, int(v * n + 0.5))])
        lines.append("".join(row).rstrip())
    return "\n".join(lines).strip("\n")


def selfcheck():
    img = Image.new("RGB", (40, 40), (245, 168, 0))
    for x in range(15, 25):
        for y in range(15, 25):
            img.putpixel((x, y), (0, 0, 0))
    bg = flood_bg(img)
    assert bg[0][0] and bg[39][39], "flat border colour not detected as background"
    assert not bg[20][20], "subject marked as background"


if __name__ == "__main__":
    selfcheck()
    p = sys.argv[1] if len(sys.argv) > 1 else "assets/Catophile.jpg"
    r = int(sys.argv[2]) if len(sys.argv) > 2 else 27
    g = float(sys.argv[3]) if len(sys.argv) > 3 else 0.64
    print(render(p, rows=r, gain=g))
