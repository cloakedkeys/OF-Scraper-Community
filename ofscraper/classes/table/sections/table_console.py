import threading

from textual.widgets import RichLog

import ofscraper.utils.logs.logger as logger


class OutConsole(RichLog):
    _owner_app = None

    def on_mount(self) -> None:
        self._owner_app = self.app

    def write(self, *args, **kwargs):
        owner = self._owner_app
        if owner is None or not owner.is_running:
            return self
        if threading.get_ident() != owner._thread_id:
            try:
                owner.call_later(self._write_ui, *args, **kwargs)
            except RuntimeError:
                # The event loop closed after the running check.
                return self
            return self
        return self._write_ui(*args, **kwargs)

    def _write_ui(self, *args, **kwargs):
        if not self.is_attached or self._owner_app is None:
            return self
        return super().write(*args, **kwargs)

    def on_unmount(self) -> None:
        self._owner_app = None
        # the table app is closing: stop the log from writing here
        logger.remove_widget(self)
