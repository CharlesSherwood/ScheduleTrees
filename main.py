"""Course Schedule System using a BST or AVL tree for storage.

Run with:  python main.py          (loads courses_2023.csv next to this file)
           python main.py other.csv
"""

import sys
from pathlib import Path

from schedule import Schedule
from schedule_item import ScheduleItem

DEFAULT_FILE = "courses_2023.csv"


def show_items(items):
    """Print a header, aligned rows, and a result count."""
    if not items:
        print("No matching courses found.")
        return
    print(ScheduleItem.header_row())
    print("-" * 70)
    for item in items:
        print(item.format_row())
    print(f"\nTotal results: {len(items)}")


def ask(label):
    """Prompt for one value; blank is allowed."""
    return input(f"{label}: ").strip()


def choose_backend():
    """Ask which tree to use; return 'BST' or 'AVL'."""
    while True:
        print("\nChoose the storage tree:")
        print("1. Binary Search Tree (BST)")
        print("2. AVL Tree")
        choice = input("Enter 1 or 2: ").strip()
        if choice == "1":
            return "BST"
        if choice == "2":
            return "AVL"
        print(f"'{choice}' is not a valid choice.")


def load_schedule(backend, path):
    """Build a Schedule with the chosen backend, reading the CSV in file order.

    Returns the Schedule, or None (after printing a message) on failure.
    """
    schedule = Schedule(backend)
    try:
        count = schedule.load_csv(path)
    except FileNotFoundError:
        print(f"Could not find the schedule file: {path}")
        print(f"Place {DEFAULT_FILE} next to main.py or pass a file path.")
        return None
    except ValueError as error:
        print(f"Could not read the schedule file: {error}")
        return None
    print(f"Loaded {count} unique course sections into the {backend} tree.")
    if schedule.warnings:
        print(f"{len(schedule.warnings)} warning(s); first few:")
        for warning in schedule.warnings[:3]:
            print(f"  WARNING: {warning}")
    return schedule


def run_search(schedule, use_key, use_surname):
    """Gather criteria, search, and display; report blank searches."""
    subject = catalog = section = surname = ""
    if use_key:
        print("Leave a field blank to ignore it.")
        subject = ask("Subject (e.g. BIO)")
        catalog = ask("Catalog (e.g. 141)")
        section = ask("Section (e.g. D01)")
    if use_surname:
        surname = ask("Instructor surname")
    try:
        show_items(schedule.search(subject, catalog, section, surname))
    except ValueError as error:
        print(error)


def run_full_key_lookup(schedule):
    """All three key parts are required."""
    subject = ask("Subject (e.g. BIO)")
    catalog = ask("Catalog (e.g. 141)")
    section = ask("Section (e.g. D01)")
    if not (subject and catalog and section):
        print("Subject, catalog and section are all required for this lookup.")
        return
    item = schedule.get_section(subject, catalog, section)
    show_items([item] if item else [])


def menu_text(schedule):
    return f"""
COURSE SCHEDULE SYSTEM  [active tree: {schedule.backend}]
1. Display the full schedule
2. Find a course section by full key
3. Search by any combination of key fields
4. Search by instructor surname
5. Search by key fields AND instructor surname
6. Switch tree (BST <-> AVL)
7. Show tree height
0. Exit"""


def run_menu(schedule, path):
    """Show the menu until the user chooses 0. Returns when done."""
    while True:
        print(menu_text(schedule))
        choice = input("Enter your choice: ").strip()
        if choice == "1":
            show_items(schedule.get_all())
        elif choice == "2":
            run_full_key_lookup(schedule)
        elif choice == "3":
            run_search(schedule, use_key=True, use_surname=False)
        elif choice == "4":
            run_search(schedule, use_key=False, use_surname=True)
        elif choice == "5":
            run_search(schedule, use_key=True, use_surname=True)
        elif choice == "6":
            other = "AVL" if schedule.backend == "BST" else "BST"
            # Reload from the file so both trees get the same insertion order.
            new_schedule = load_schedule(other, path)
            if new_schedule is not None:
                schedule = new_schedule
                print(f"Now using the {schedule.backend} tree.")
        elif choice == "7":
            print(
                f"{schedule.backend} tree: {len(schedule)} unique sections, "
                f"height {schedule.height()}"
            )
        elif choice == "0":
            print("Goodbye.")
            return
        else:
            print(f"'{choice}' is not a valid choice. Enter 0-7.")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        Path(__file__).resolve().parent / DEFAULT_FILE
    )
    schedule = load_schedule(choose_backend(), path)
    if schedule is None:
        return
    run_menu(schedule, path)


if __name__ == "__main__":
    main()
 