from __future__ import annotations

from pathlib import Path
from tkinter import PhotoImage

IMAGE_DIR = Path(__file__).resolve().parent.parent / "assets" / "images"


class ImageStore:
    """Loads each PNG once and remembers every size it has been asked for.

    Before, every button/card re-ran `.subsample()` on a fresh copy of a 500x500 image.
    Now:  images.get("user", shrink=10)  is computed the first time and reused after.
    """

    def __init__(self, folder: Path = IMAGE_DIR):
        self._folder = folder
        self._originals: dict[str, PhotoImage] = {}
        self._scaled: dict[tuple[str, int], PhotoImage] = {}

    def preload(self) -> None:
        """Decode every image up front (App calls this before the window is shown)."""
        for path in sorted(self._folder.glob("*.png")):
            self._original(path.stem)

    def get(self, name: str, shrink: int = 1) -> PhotoImage:
        """`name` is the file name without .png; `shrink=10` makes it 10x smaller."""
        key = (name, shrink)
        if key not in self._scaled:
            original = self._original(name)
            self._scaled[key] = original.subsample(shrink) if shrink > 1 else original
        return self._scaled[key]

    def _original(self, name: str) -> PhotoImage:
        if name not in self._originals:
            self._originals[name] = PhotoImage(file=str(self._folder / f"{name}.png"))
        return self._originals[name]
