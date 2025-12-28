import unittest
from preflight.models.file_tree import FileTree, FileTreeNode
from preflight.models.file_dependencies import GridMarketsAsset

class TestFileTreeNode(unittest.TestCase):

    def setUp(self):
        self.asset = GridMarketsAsset(file_paths=["/child1"], name="child1")
        self.root = FileTreeNode("root", path="root")
        self.dir_root = FileTreeNode("/", path="/")
        self.child1 = FileTreeNode("child1", path="/child1", asset=self.asset)
        self.child2 = FileTreeNode("child2", path="/child2")
        self.root.addChild(self.dir_root)
        self.dir_root.addChild(self.child1)
        self.dir_root.addChild(self.child2)

    def test_add_child(self):
        new_child = FileTreeNode("new_child", parent=self.dir_root, path="/new_child")
        self.dir_root.addChild(new_child)
        self.assertIn(new_child, self.dir_root.children)

    def test_remove_child(self):
        self.child1.remove()
        self.assertNotIn(self.child1, self.dir_root.children)

    def test_child(self):
        self.assertEqual(self.dir_root.child(0), self.child1)
        self.assertEqual(self.dir_root.child(1), self.child2)
        with self.assertRaises(IndexError):
            self.dir_root.child(2)

    def test_child_count(self):
        self.assertEqual(self.dir_root.childCount(), 2)

    def test_row(self):
        self.assertEqual(self.child1.row(), 0)
        self.assertEqual(self.child2.row(), 1)

    def test_sort_children(self):
        unsorted_child = FileTreeNode("a_child", parent=self.dir_root, path="/a_child")
        self.dir_root.addChild(unsorted_child)
        self.root.sortChildren()
        self.assertEqual(self.dir_root.children[0], unsorted_child)

    def test_find_node(self):
        hierarchy = ["/", "child1"]
        self.assertEqual(self.root.findNode(hierarchy), self.child1)

    def test_repr(self):
        self.assertIsInstance(repr(self.root), str)

    def test_print_tree(self):
        self.root.printTree()

class TestFileTree(unittest.TestCase):

    def setUp(self):
        self.asset1 = GridMarketsAsset(file_paths=["/child2"], name="child2", default_frame_spec="1")
        self.asset2 = GridMarketsAsset(file_paths=["/child1/grandchild.0001.exr", "/child1/grandchild.0002.exr"], name="grandchild.$F4.exr", default_frame_spec="1-2")
        self.tree = FileTree([self.asset1, self.asset2])

    def test_get_leaf_paths(self):
        leaf_paths = self.tree.getLeafPaths()
        self.assertEqual(leaf_paths, ["/child1/grandchild.$F4.exr", "/child2"])

    def test_total_upload_files(self):
        self.asset1.upload = True
        self.asset2.upload = True
        self.assertEqual(self.tree.totalUploadFiles(), 3)


if __name__ == "__main__":
    unittest.main()