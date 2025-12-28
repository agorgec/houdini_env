import unittest
from preflight.models.tree import Tree, TreeNode

class TestTreeNode(unittest.TestCase):

    def setUp(self):
        self.root = TreeNode("root")
        self.child1 = TreeNode("child1")
        self.child2 = TreeNode("child2")
        self.root.addChild(self.child1)
        self.root.addChild(self.child2)

    def test_add_child(self):
        new_child = TreeNode("new_child")
        self.root.addChild(new_child)
        self.assertIn(new_child, self.root.children)
        new_child2 = TreeNode("new_child2")
        new_child.addChild(new_child2)
        self.assertIn(new_child2, new_child.children)

    def test_remove(self):
        self.child1.remove()
        self.assertNotIn(self.child1, self.root.children)

    def test_child(self):
        self.assertEqual(self.root.child(0), self.child1)
        self.assertEqual(self.root.child(1), self.child2)
        with self.assertRaises(IndexError):
            self.root.child(2)

    def test_child_count(self):
        self.assertEqual(self.root.childCount(), 2)

    def test_row(self):
        self.assertEqual(self.child1.row(), 0)
        self.assertEqual(self.child2.row(), 1)

    def test_sort_children(self):
        unsorted_child = TreeNode("a_child")
        self.root.addChild(unsorted_child)
        self.root.sortChildren()
        self.assertEqual(self.root.children[0], unsorted_child)

    def test_find_node(self):
        hierarchy = ["child1"]
        self.assertEqual(self.root.findNode(hierarchy), self.child1)

    def test_repr(self):
        self.assertIsInstance(repr(self.root), str)

    def test_print_tree(self):
        self.root.printTree()


if __name__ == "__main__":
    unittest.main()