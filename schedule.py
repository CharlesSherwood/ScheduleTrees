"""Schedule: course sections stored in a BSTMap or an AVLTreeMap."""

import csv

from schedule_item import ScheduleItem
from search_trees import AVLTreeMap, BSTMap

REQUIRED_COLUMNS = [
    "Subject", "Catalog", "Section", "Component", "Session",
    "Units", "TotEnrl", "CapEnrl", "Instructor",
]

BACKENDS = {"BST": BSTMap, "AVL": AVLTreeMap}


class Schedule:
    """A schedule whose storage is a search tree chosen at construction.

    Values are ScheduleItem objects stored under (subject, catalog, section)
    tuple keys. Only the tree interface (insert, search, inorder_items,
    height) is used, so both backends behave the same way.
    """

    def __init__(self, backend="BST"):
        """Create an empty schedule.

        Args:
            backend: "BST" or "AVL".

        Raises:
            ValueError: If backend is not a known name.
        """
        if backend not in BACKENDS:
            raise ValueError(f"Unknown backend '{backend}'. Choose BST or AVL.")
        self.backend = backend
        self._tree = BACKENDS[backend]()
        self._count = 0
        self.warnings = []

    def __len__(self):
        """Return the number of unique stored keys."""
        return self._count

    def add_entry(self, item):
        """Store item unless its key already exists.

        The supplied insert() replaces an existing value, so the key is
        checked first: a repeated key is skipped with a warning and the
        first record is kept (the same policy as the dictionary project).

        Returns:
            True if stored, False if skipped as a repeated key.
        """
        key = item.get_key()
        if self._tree.search(key) is not None:
            self.warnings.append(
                f"Repeated key {key} skipped; the first record was kept."
            )
            return False
        self._tree.insert(key, item)
        self._count += 1
        return True

    def load_csv(self, path):
        """Load sections from a CSV file, in file order.

        Malformed rows (blank key field or non-integer Units/TotEnrl/CapEnrl)
        are skipped and reported in self.warnings with their line number.

        Returns:
            The number of unique sections stored by this call.

        Raises:
            FileNotFoundError: If path does not exist.
            ValueError: If a required column is missing.
        """
        loaded = 0
        with open(path, newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise ValueError(f"CSV is missing required column(s): {', '.join(missing)}")
            for row in reader:
                line = reader.line_num
                try:
                    item = self._row_to_item(row)
                except ValueError as error:
                    self.warnings.append(f"Line {line} skipped: {error}")
                    continue
                if self.add_entry(item):
                    loaded += 1
                else:
                    self.warnings[-1] = f"Line {line}: {self.warnings[-1]}"
        return loaded

    @staticmethod
    def _row_to_item(row):
        """Convert one DictReader row to a ScheduleItem or raise ValueError."""
        for column in ("Subject", "Catalog", "Section"):
            if not (row.get(column) or "").strip():
                raise ValueError(f"blank {column}")
        try:
            units = int(row["Units"])
            tot_enrl = int(row["TotEnrl"])
            cap_enrl = int(row["CapEnrl"])
        except (TypeError, ValueError):
            raise ValueError("Units, TotEnrl and CapEnrl must be whole numbers")
        return ScheduleItem(
            subject=row["Subject"].strip(),
            catalog=row["Catalog"].strip(),
            section=row["Section"].strip(),
            component=(row["Component"] or "").strip(),
            session=(row["Session"] or "").strip(),
            units=units,
            tot_enrl=tot_enrl,
            cap_enrl=cap_enrl,
            instructor=(row["Instructor"] or "").strip(),
        )

    def get_section(self, subject, catalog, section):
        """Return the item for a complete key, or None."""
        key = (subject.strip().upper(), catalog.strip(), section.strip().upper())
        return self._tree.search(key)

    def get_all(self):
        """Return every section in key order (an inorder traversal)."""
        return [item for _key, item in self._tree.inorder_items()]

    def search(self, subject="", catalog="", section="", surname=""):
        """Return matching sections in key order. Blank criteria are ignored.

        All supplied criteria must match (logical AND) by equality. Subject,
        section and surname are case-insensitive. A complete key uses the
        tree's search(); any other combination filters an inorder traversal.

        Raises:
            ValueError: If every criterion is blank.
        """
        subject = subject.strip().upper()
        catalog = catalog.strip()
        section = section.strip().upper()
        surname = surname.strip().casefold()

        if not (subject or catalog or section or surname):
            raise ValueError("Enter at least one search criterion.")

        if subject and catalog and section:
            item = self._tree.search((subject, catalog, section))
            candidates = [item] if item is not None else []
        else:
            candidates = self.get_all()

        matches = []
        for item in candidates:
            key_subject, key_catalog, key_section = item.get_key()
            if subject and key_subject != subject:
                continue
            if catalog and key_catalog != catalog:
                continue
            if section and key_section != section:
                continue
            if surname and item.instructor_surname() != surname:
                continue
            matches.append(item)
        return matches

    def height(self):
        """Return the height of the underlying tree (-1 when empty)."""
        return self._tree.height()
