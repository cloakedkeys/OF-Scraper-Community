from ofscraper.classes.table.fields.selectfield import SelectField
from ofscraper.utils import settings


class DownloadField(SelectField):
    def __init__(self, name: str, label: str | None = None) -> None:
        super().__init__(name=name, classes="container", label=label)

    def default_label(self):
        return "Download Type (Normal vs DRM/Protected)"

    def choices(self):
        download_type = settings.get_settings().download_type
        return [
            self.choice(
                "Normal Download", "normal", "normal", download_type in ("normal", None)
            ),
            self.choice(
                "Protected Download",
                "protected",
                "protected",
                download_type in ("protected", None),
            ),
        ]

    def update_table_val(self, val):
        if val == "n/a":
            self.show_only("normal", "protected")
        else:
            self.show_only(*([val] if val in self._selections else []))

    def compare(self, value):
        # With both types checked, rows without a download type are shown too
        selected = self.selected
        return len(selected) == 2 or value in selected
