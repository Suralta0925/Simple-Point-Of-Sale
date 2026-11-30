FONT_FAMILY = "Arial"


def font(size: int, bold: bool = False) -> tuple:
    """Build a Tk font tuple, e.g. font(SIZE['text'], bold=True)."""
    return (FONT_FAMILY, size, "bold") if bold else (FONT_FAMILY, size)
