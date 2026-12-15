from ofscraper.classes.table.inputs.filterinput import FilterInput


class StrInput(FilterInput):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, type="text", **kwargs)

    def select_exact(self, username):
        self.value = f"={username}"

    def update_table_val(self, val):
        self.value = val

    def reset(self):
        self.value = ""

    def compare(self, value):
        if self.value == "":
            return True
        if self.value.startswith("="):
            return self.value[1:].strip().lower() == str(value).lower()
        # part of a name is enough
        return self.value.strip().lower() in str(value).lower()
