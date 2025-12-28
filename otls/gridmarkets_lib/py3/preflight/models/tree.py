from abc import ABC
from abc import abstractmethod
from typing import TypeVar

from preflight.utils import logger


class TreeNode:
    """Represents a single node in a tree."""

    def __init__(self, name, parent=None, tree=None, display_name=None):
        """Initialize a TreeNode instance.

        Args:
            name (str): The name of the node.
            parent (TreeNode, optional): The parent node. Defaults to None.
            tree (Tree, optional): The tree object that the node belongs to. Defaults to None.
            display_name (str, optional): The display name of the node. Defaults to None.
        """
        self.name = name
        self._display_name = display_name or name
        self.parent = parent
        self.children = []
        self.tree = tree
        self._expanded = True
        self.attribs_to_merge = []  # List of attributes to merge when merging trees

    @property
    def displayName(self):
        """Return the display name of the node.

        Returns:
            str: The display name of the node.
        """
        return self._display_name

    @displayName.setter
    def displayName(self, name):
        """Set the display name of the node."""
        self._display_name = name

    @property
    def expanded(self):
        """Get the expanded status of the node. This is used to keep track of the expanded state of the node in the tree UI.

        Returns:
            bool: The expanded status of the node.
        """
        return self._expanded

    @expanded.setter
    def expanded(self, value):
        """Set the expanded status of the node and recursively set the expanded status of all children."""
        self._expanded = value
        if not value:
            for child in self.children:
                child.expanded = False

    def _toggleParentAttr(self, attribute, value):
        """Toggle the parent's attribute if all children have the same value.

        Args:
            attribute (str): The name of the attribute to toggle.
            value (Any): The value to set for the attribute.
        """
        if self.parent:
            if value:
                setattr(self.parent, attribute, value)
                self.parent._toggleParentAttr(attribute, value)

            else:
                # Check if all siblings have the same value
                all_siblings_same = all(
                    getattr(sibling, attribute) == value for sibling in self.parent.children
                )
                if all_siblings_same:
                    # Set parent to the same value and propagate upward
                    setattr(self.parent, attribute, value)
                    self.parent._toggleParentAttr(attribute, value)

    def _toggleChildrenAttr(self, attribute, value):
        """Toggle all children to match the current value.

        Args:
            attribute (str): The name of the attribute to toggle.
            value (Any): The value to set for the attribute.
        """
        for child in self.children:
            if getattr(child, attribute) != value:
                setattr(child, attribute, value)
                child._toggleChildrenAttr(attribute, value)


    def addChild(self, child):
        """Add a child node to the current node.

        Args:
            child (TreeNode): The child node to add.
        """
        child.parent = self
        self.children.append(child)

    def remove(self):
        """Remove the current node from its parent and recursively remove the parent if it has no other children.

        This method performs the following actions:
        1. Removes the current node from its parent's children list.
        2. Sets the current node's parent to None.
        3. If the parent node has no other children, recursively removes the parent node.
        """
        if self.parent:
            parent_node = self.parent

            # Remove this node from the parent's children
            parent_node.children.remove(self)
            self.parent = None

            # Check if the parent now has no children
            if not parent_node.children:
                # Recursively remove the parent
                parent_node.remove()

    def child(self, row):
        """Retrieve the child node at the specified row index.

        Args:
            row (int): The index of the child node to retrieve.

        Returns:
            TreeNode: The child node at the specified index.

        Raises:
            IndexError: If the row index is out of range.
        """
        if row < 0 or row >= len(self.children):
            print(f"Error in node: {self.name}, children count: {len(self.children)}, requested index: {row}")
            raise IndexError(f"Invalid child index: {row}")
        return self.children[row]

    def childCount(self):
        """Get the number of child nodes.

        Returns:
            int: The number of child nodes.
        """
        return len(self.children)

    def row(self):
        """Get the row index of the current node within its parent's children list.

        Returns:
            int: The row index of the current node. Returns 0 if the node has no parent.
        """
        if self.parent:
            return self.parent.children.index(self)
        return 0

    def sortChildren(self):
        """Sort children nodes and recursively sort their children."""
        self.children.sort()
        for child in self.children:
            child.sortChildren()

    def findNode(self, hierarchy):
        """Find a node based on a hierarchy list, starting from this node's children.

        This method traverses the tree structure starting from the current node's children
        and follows the hierarchy list to find the target node.

        Args:
            hierarchy (iterable[str]): A list of node names representing the hierarchy path to follow.

        Returns:
            TreeNode or None: The node corresponding to the hierarchy path if found, otherwise None.
        """
        if not hierarchy:
            return None

        next_name = hierarchy[0]
        for child in self.children:
            if child.name == next_name:
                if len(hierarchy) == 1:
                    return child
                return child.findNode(hierarchy[1:])

    def __lt__(self, other):
        return self.name < other.name

    def __repr__(self):
        return (f"TreeNode(name={self.name!r}, parent={self.parent!r}, tree={self.tree!r}, "
               f"display_name={self.displayName!r} - children={len(self.children)!r})")

    def printTree(self, level=0):
        """Print the tree structure starting from the current node.

        This method prints the current node and recursively prints all its children
        with indentation to represent the tree structure.

        Args:
            level (int, optional): The current level of indentation. Defaults to 0.
        """
        indent = " " * (level * 4)
        print(indent, self)
        for child in self.children:
            child.printTree(level + 1)


T = TypeVar("T", bound=TreeNode)


class Tree(ABC):
    """Builds a hierarchical tree structure from a list of TreeNodes."""

    @property
    @abstractmethod
    def root(self):
        """The root node of the tree."""
        raise NotImplementedError

    @abstractmethod
    def _buildTree(self, data):
        """Builds a tree structure from the given data."""
        raise NotImplementedError

    def getLeafNodes(self):
        """
        Extract all leaf nodes (nodes with no children).

        Returns:
            list[T]: List of leaf nodes.
        """
        def _collectLeaves(node):
            if not node.children:
                return [node]
            leaves = []
            for child in node.children:
                leaves.extend(_collectLeaves(child))
            return leaves
        return _collectLeaves(self.root)

    def updateParentAttributes(self, node, attribute, value):
        """
        Update parent nodes' attributes to the specified value.

        Args:
            node (T): The starting node to propagate attributes upward.
            attribute (str): The name of the attribute to update.
            value: The value to set for the attribute.
        """
        current = node
        while current.parent:
            parent = current.parent
            setattr(parent, attribute, value)
            current = parent

    def mergeWith(self, other_tree):
        """
        Merge another Tree into this tree.

        Args:
            other_tree (FileTree): The tree to merge with this one.
        """

        def _mergeNodes(node1, node2):
            for child2 in node2.children:
                # Check if a child with the same name exists in node1
                existing_child = next((child for child in node1.children if child.name == child2.name), None)
                if existing_child:
                    if existing_child.attribs_to_merge:
                        # Merge attributes from child2 to existing_child
                        for attr in existing_child.attribs_to_merge:
                            child2_value = getattr(child2, attr, None)
                            existing_child_value = getattr(existing_child, attr, None)

                            if child2_value:  # Ensure child2 has a value for this attribute
                                if existing_child_value is None:
                                    # If existing value is None, initialize it with child2's value
                                    setattr(existing_child, attr, list(child2_value))
                                else:
                                    # Merge lists, ensuring no duplicates
                                    for val in child2_value:
                                        if val not in existing_child_value:
                                            existing_child_value.append(val)

                    # Recursively merge their children
                    logger.debug(f"Skipping merge of {child2.path} because it already exists.")
                    _mergeNodes(existing_child, child2)
                else:
                    # Directly add child2 to node1 and preserve its structure
                    child2.parent = node1
                    node1.addChild(child2)

        _mergeNodes(self.root, other_tree.root)
        self.root.sortChildren()

    def printTree(self):
        """Print the tree structure starting from the current node.

        This method prints the current node and recursively prints all its children
        with indentation to represent the tree structure.
        """
        self.root.printTree()

    def findNode(self, hierarchy):
        """Find a node based on a hierarchy list, starting from the root node.

        This method traverses the tree structure starting from the root node
        and follows the hierarchy list to find the target node.

        Args:
            hierarchy (iterable[str]): A list of node names representing the hierarchy path to follow.

        Returns:
            FileTreeNode or None: The node corresponding to the hierarchy path if found, otherwise None.
        """
        return self.root.findNode(hierarchy)

    def setAttributeOnAllNodes(self, attr, value):
        """Traverse all nodes in the tree and set the specified attribute to the given value.

        Args:
            attr (str): The name of the attribute to set.
            value: The value to set for the attribute.
        """
        def _setAttr(node):
            setattr(node, attr, value)
            for child in node.children:
                _setAttr(child)

        _setAttr(self.root)

    def __repr__(self):
        return f"Tree(root={self.root!r})"
