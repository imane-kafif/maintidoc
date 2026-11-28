from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path("data/test_photos")
out.mkdir(parents=True, exist_ok=True)
try:
    font = ImageFont.load_default(size=44)
except TypeError:
    font = ImageFont.load_default()

COULEURS = {"vert": (40, 170, 90), "orange": (240, 150, 30), "rouge": (210, 60, 60)}


def panneau(nom, allume, etiquette=None):
    im = Image.new("RGB", (900, 500), (40, 44, 52))
    d = ImageDraw.Draw(im)
    d.rectangle((30, 30, 870, 470), outline=(120, 130, 140), width=6)
    d.text((60, 50), "SAN-LAB 2000", fill=(230, 230, 230), font=font)
    for i, (n, c) in enumerate(COULEURS.items()):
        x = 200 + i * 250
        d.ellipse((x - 60, 180, x + 60, 300), fill=c if n == allume else (70, 70, 70),
                  outline=(200, 200, 200), width=4)
    if etiquette:
        d.text((60, 380), etiquette, fill=(255, 255, 255), font=font)
    im.save(out / nom)


panneau("panneau_orange.png", "orange")
panneau("panneau_al01.png", "orange", "AL-01")
print("images creees dans", out)
