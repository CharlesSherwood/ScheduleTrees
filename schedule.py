"""Schedule: course sections stored in a BSTMap or an AVLTreeMap."""

import csv

from schedule_item import ScheduleItem
from search_trees import AVLTreeMap, BSTMap

REQUIRED_COLUMNS = [
    "Subject", "Catalog", "Section", "Component", "Session",
    "Units", "TotEnrl", "CapEnrl", "Instructor",
]

BACKENDS = {"BST": BSTMap, "AVL": AVLTreeMap}

