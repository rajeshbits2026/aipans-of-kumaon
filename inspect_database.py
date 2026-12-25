from PIL import Image
from pathlib import Path

for name in ["artwork-08.jpeg", "artwork-13.jpeg"]:
    print(f"\n{name}")

    for folder in ["images/artwork", "static/images/artwork"]:
        path = Path(folder) / name

        with Image.open(path) as img:
            print(
                folder,
                "| Dimensions:", img.size,
                "| Format:", img.format
            )