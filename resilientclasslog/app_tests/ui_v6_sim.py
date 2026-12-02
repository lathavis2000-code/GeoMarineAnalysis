"""T14/T26 helper: colour-vision simulation (Machado et al. 2009, severity 1.0, linear RGB) of the v6 screenshots, a greyscale pass and contact sheets.
Usage: python3 app_tests/ui_v6_sim.py   (reads shots_v6/ui_<STATE>_<W>_<theme>.png, writes *_protan/_deutan/_tritan/_grey.png and sheet_<STATE>.png)"""
import sys, os, glob
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "shots_v6")
M = {"protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
     "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
     "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]}
def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def gam(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - 0.055)
def sim(img, kind):
    a = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0; L = lin(a)
    if kind == "grey":
        y = 0.2126 * L[..., 0] + 0.7152 * L[..., 1] + 0.0722 * L[..., 2]; o = np.stack([y, y, y], -1)
    else: o = L @ np.array(M[kind]).T
    return Image.fromarray((gam(o) * 255 + 0.5).astype(np.uint8))
def main():
    states = sorted({os.path.basename(p).split("_")[1] for p in glob.glob(os.path.join(OUT, "ui_*_*_*_normal.png"))}) or sorted({os.path.basename(p).split("_")[1] for p in glob.glob(os.path.join(OUT, "ui_*.png"))})
    kinds = ["normal", "protan", "deutan", "tritan", "grey"]
    for p in sorted(glob.glob(os.path.join(OUT, "ui_*_*_*.png"))):
        b = os.path.basename(p)
        if any(b.endswith("_" + k + ".png") for k in kinds[1:]) or b.startswith("sheet_"): continue
        img = Image.open(p)
        for k in kinds[1:]: sim(img, k).save(p[:-4] + "_" + k + ".png")
    for st in states:
        for w in (390, 1280):
            tiles = []
            for th in ("light", "dark"):
                row = []
                for k in kinds:
                    f = os.path.join(OUT, f"ui_{st}_{w}_{th}" + ("" if k == "normal" else "_" + k) + ".png")
                    if os.path.exists(f): row.append((f"{th} {k}", Image.open(f).convert("RGB")))
                if row: tiles.append(row)
            if not tiles: continue
            scale = 0.5 if w == 390 else 0.28
            cells = [[(n, im.resize((int(im.width * scale), int(im.height * scale)))) for n, im in r] for r in tiles]
            cw = max(i.width for r in cells for _, i in r); ch = max(i.height for r in cells for _, i in r)
            sheet = Image.new("RGB", (cw * len(cells[0]) + 10 * (len(cells[0]) + 1), (ch + 22) * len(cells) + 10), (200, 200, 200)); d = ImageDraw.Draw(sheet)
            for ri, r in enumerate(cells):
                for ci, (n, im) in enumerate(r):
                    x = 10 + ci * (cw + 10); y = 10 + ri * (ch + 22); d.text((x, y), f"{st} {w} {n}", fill=(0, 0, 0)); sheet.paste(im, (x, y + 14))
            sheet.save(os.path.join(OUT, f"sheet_{st}_{w}.png"))
if __name__ == "__main__": main()
