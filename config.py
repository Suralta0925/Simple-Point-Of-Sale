"""Everything you might want to change, in one place."""

APP_TITLE = "QuickMart POS"
WINDOW_SIZE = (1500, 850)  # (width, height); shrinks automatically on a smaller screen

COLORS = {
    "primary": "#2563EB",    # blue: main buttons, selected sidebar item
    "secondary": "#F59E0B",  # amber: button hover
    "highlight": "#16A34A",  # green
    "danger": "#DC2626",     # red: delete, errors
    "white": "#FFFFFF",
    "lightGray": "#F8FAFC",  # page background
    "borderGray": "#E2E8F0",
    "darkNavy": "#1E293B",   # main text
    "muted": "#64748B",      # secondary text
    "selected": "#DBEAFE",   # selected table row
}

SIZE = {"title": 45, "subtitle": 30, "text2": 20, "text": 15, "smaller": 12}
FONT_FAMILY = "Arial"


def font(size, bold=False):
    """font(SIZE['text'], bold=True) -> a Tk font tuple."""
    return (FONT_FAMILY, size, "bold") if bold else (FONT_FAMILY, size)


# ------------------------------------------------------------------------------------------------
# DATABASE SETTINGS - not used by the UI. Read these from the code you write in database/.
# ------------------------------------------------------------------------------------------------
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_NAME = "quickmart"
DB_USER = "quickmart"
DB_PASSWORD = ""      # do not commit your real password to git
POOL_SIZE = 5
