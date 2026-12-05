"""Make flat synthetic OCR test cards. These are not camera photographs."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def font(size):
    for name in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(name).is_file():
            return ImageFont.truetype(name, size)
    raise RuntimeError("Install Arial or DejaVu Sans to regenerate the cards")


def card(unit, station):
    image = Image.new("RGB", (1200, 720), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((25, 25, 1175, 695), outline="black", width=4)
    draw.text((70, 55), "SYNTHETIC TEST IMAGE - NOT A PHOTO", fill="black", font=font(28))
    draw.text((80, 220), unit, fill="black", font=font(170))
    draw.text((780, 260), station, fill="black", font=font(120))
    draw.text((80, 570), "Carton label", fill="black", font=font(30))
    draw.text((780, 570), "Rack card", fill="black", font=font(30))
    return image


if __name__ == "__main__":
    directory = Path(__file__).parent
    for name, unit, station in (("j17-g1.png", "J17", "G1"), ("j17-r1.png", "J17", "R1"),
                                ("j18-r2.png", "J18", "R2"), ("unreadable-r2.png", "J1?", "R2"),
                                ("unknown-j42-r2.png", "J42", "R2")):
        card(unit, station).save(directory / name)
