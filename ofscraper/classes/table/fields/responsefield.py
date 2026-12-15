from ofscraper.classes.table.fields.selectfield import SelectField

# (value, id suffix) for each post type, in the order the list shows them
RESPONSE_TYPES = (
    ("Timeline", "timeline"),
    ("Archived", "archived"),
    ("Pinned", "pinned"),
    ("Streams", "stream"),
    ("Stories", "stories"),
    ("Highlights", "highlights"),
    ("Messages", "message"),
)

ALIASES = {
    "Stream": "Streams",
    "Message": "Messages",
    "Highlight": "Highlights",
    "Story": "Stories",
}


class ResponseField(SelectField):
    def __init__(self, name: str, label: str | None = None) -> None:
        super().__init__(name=name, classes="container", label=label)

    def default_label(self):
        return "Post Type (checked = shown)"

    def choices(self):
        return [
            self.choice(value, value, suffix, True) for value, suffix in RESPONSE_TYPES
        ]

    @staticmethod
    def _normalize(value):
        normalized = str(value or "").strip().capitalize()
        return ALIASES.get(normalized, normalized)

    def update_table_val(self, val):
        value = self._normalize(val)
        self.show_only(*([value] if value in self._selections else []))

    def compare(self, value):
        return self._normalize(value) in self.selected
