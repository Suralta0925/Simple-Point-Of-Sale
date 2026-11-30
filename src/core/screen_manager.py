from __future__ import annotations

from tkinter import Frame, Tk


class BaseScreen(Frame):
    """Parent class of every full-window screen (login, admin, cashier...).

    A screen is built with (master, app) so it can reach the shared objects
    (app.session, app.images, app.user_service) without importing other screens.
    """

    def __init__(self, master, app, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app


class ScreenManager:
    """Swaps which screen fills the window."""

    def __init__(self, root: Tk, app):
        self._root = root
        self._app = app
        self._current: BaseScreen | None = None

    def show(self, screen_cls: type[BaseScreen]) -> None:
        # Build the new screen first and lay it on top of the old one, *then* remove
        # the old one. The window is never blank between screens (no flicker).
        new_screen = screen_cls(self._root, self._app)
        new_screen.place(relwidth=1, relheight=1)
        new_screen.update_idletasks()

        old_screen, self._current = self._current, new_screen
        if old_screen is not None:
            old_screen.destroy()
