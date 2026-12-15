import threading

from textual.widgets import RichLog

import ofscraper.utils.logs.logger as logger


class OutConsole(RichLog):
    def write(self, *args, **kwargs):
        if not self.is_attached:
            return self
        if threading.get_ident() != self.app._thread_id:
            self.call_later(super().write, *args, **kwargs)
            return self
        return super().write(*args, **kwargs)

    def on_unmount(self) -> None:
        # the table app is closing: stop the log from writing here
        logger.remove_widget(self)
