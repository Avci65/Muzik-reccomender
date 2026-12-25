"""Puts the pictures of one deck on a contact sheet: python qa/sheet.py <folder> <deck> <out.png> [columns] [scenes]"""
import sys
from pathlib import Path

from PIL import Image

folder, deck, out = sys.argv[1:4]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 3
want = {int(x) for x in sys.argv[5].split(",")} if len(sys.argv) > 5 else None
files = [f for f in sorted(Path(folder).glob(f"{deck}-[0-9]*.png")) if not want or int(f.stem.split("-")[-1].split(".")[0]) in want]
w = 2000 // cols
h = round(w * 9 / 16)
sheet = Image.new("RGB", (cols * w, -(-len(files) // cols) * h))
for i, f in enumerate(files):
    sheet.paste(Image.open(f).convert("RGB").resize((w - 6, h - 6), Image.LANCZOS), (i % cols * w, i // cols * h))
sheet.save(out)
print(len(files), "pictures")
