"""Draw the app icon and write icon.png, icon.ico and icon.icns.

Needs Pillow (pip install pillow). Run again after changing the drawing,
then commit the files in packaging/icons.
"""

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "icons"
SIZE = 1024


def draw():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 40, SIZE - 40, SIZE - 40), radius=200, fill=(18, 52, 86, 255))
    d.ellipse((150, 150, SIZE - 150, SIZE - 150), outline=(90, 170, 230, 255), width=18)
    # a plane seen from above, nose up
    white = (245, 245, 245, 255)
    d.polygon([(512, 210), (552, 300), (552, 440), (800, 560), (800, 610), (552, 540),
               (552, 700), (640, 770), (640, 810), (512, 780), (384, 810), (384, 770),
               (472, 700), (472, 540), (224, 610), (224, 560), (472, 440), (472, 300)], fill=white)
    return img


def main():
    OUT.mkdir(exist_ok=True)
    img = draw()
    img.save(OUT / "icon.png")
    img.save(OUT / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    img.save(OUT / "icon.icns")
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
