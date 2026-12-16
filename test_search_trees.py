import math
import unittest

from search_trees import AVLTreeMap, BSTMap

BOTH = (BSTMap, AVLTreeMap)


class TestHeight(unittest.TestCase):
    def test_empty_tree_height_is_minus_one(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                self.assertEqual(tree_class().height(), -1)

    def test_single_node_height_is_zero(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                tree.insert(5, "five")
                self.assertEqual(tree.height(), 0)

    def test_ordered_insertions_10_20_30(self):
        bst, avl = BSTMap(), AVLTreeMap()
        for key in (10, 20, 30):
            bst.insert(key, str(key))
            avl.insert(key, str(key))
        self.assertEqual(bst.height(), 2)
        self.assertEqual(avl.height(), 1)
        for tree in (bst, avl):
            for key in (10, 20, 30):
                self.assertEqual(tree.search(key), str(key))

    def test_two_nodes_height_is_one(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                tree.insert(2, "b")
                tree.insert(1, "a")
                self.assertEqual(tree.height(), 1)

    def test_balanced_insertion_order_gives_same_height(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                for key in (4, 2, 6, 1, 3, 5, 7):
                    tree.insert(key, key)
                self.assertEqual(tree.height(), 2)

    def test_sorted_input_makes_bst_a_chain_but_avl_stays_short(self):
        bst, avl = BSTMap(), AVLTreeMap()
        for key in range(100):
            bst.insert(key, key)
            avl.insert(key, key)
        self.assertEqual(bst.height(), 99)
        self.assertLessEqual(avl.height(), math.ceil(1.45 * math.log2(102)))
        self.assertLess(avl.height(), bst.height())

    def test_avl_height_is_recomputed_not_read_from_stored_field(self):
        avl = AVLTreeMap()
        for key in (10, 20, 30):
            avl.insert(key, key)
        avl._root.height = 99  # corrupt the balancing field on purpose
        self.assertEqual(avl.height(), 1)


class TestMapBehavior(unittest.TestCase):
    def test_search_finds_values_and_missing_key_returns_none(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                for key in (50, 30, 70, 20, 40):
                    tree.insert(key, f"v{key}")
                self.assertEqual(tree.search(40), "v40")
                self.assertIsNone(tree.search(99))

    def test_reinserting_existing_key_updates_value_not_size(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                tree.insert(1, "old")
                tree.insert(2, "other")
                tree.insert(1, "new")
                self.assertEqual(tree.search(1), "new")
                self.assertEqual(len(list(tree.inorder_items())), 2)

    def test_inorder_items_yield_sorted_keys(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                for key in (8, 3, 10, 1, 6, 14, 4, 7, 13):
                    tree.insert(key, key * 2)
                self.assertEqual(
                    list(tree.inorder_items()),
                    [(1, 2), (3, 6), (4, 8), (6, 12), (7, 14), (8, 16), (10, 20), (13, 26), (14, 28)],
                )

    def test_tuple_keys_compare_left_to_right(self):
        for tree_class in BOTH:
            with self.subTest(tree=tree_class.__name__):
                tree = tree_class()
                for key in (("BIO", "142", "D01"), ("BIO", "141", "D02"), ("AIR", "154", "01HL")):
                    tree.insert(key, key)
                self.assertEqual(
                    [k for k, _ in tree.inorder_items()],
                    [("AIR", "154", "01HL"), ("BIO", "141", "D02"), ("BIO", "142", "D01")],
                )


if __name__ == "__main__":
    unittest.main()
