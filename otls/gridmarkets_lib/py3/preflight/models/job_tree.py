from preflight.models import job_dependencies
from preflight.models.tree import Tree
from preflight.models.tree import TreeNode


class JobTreeNode(TreeNode):
    """Represents a single node in the job tree."""

    def __init__(self, name, parent=None, tree=None, display_name=None, job_details_table=None):
        """Initialize a JobTreeNode instance.

        Args:
            name (str): The name of the node.
            parent (JobTreeNode, optional): The parent node. Defaults to None.
            tree (JobTree, optional): The tree to which this node belongs. Defaults to None.
            display_name (str, optional): The display name of the node. Defaults to None.
            job_details_table (job_dependencies.JobDetailsTable, optional): The table containing job details. Defaults to None.
        """
        super().__init__(name, parent=parent, tree=tree, display_name=display_name)
        self.job_details_table = job_details_table

    @property
    def path(self):
        """Get the path of the Houdini submission node associated to the job as a string.

        Returns:
            str: The path of the node as a string.
        """
        return self.job_details_table.job.rop_nodepath

    @property
    def node(self):
        """Get the Houdini submission node associated to the job.

        Returns:
            hou.Node: The Houdini node.
        """
        return self.job_details_table.job.node

    def __repr__(self):
        return (f"JobTreeNode(name={self.name!r}, parent={self.parent!r}, tree={self.tree!r}, "
                f"display_name={self.displayName!r}, job_details_table={self.job_details_table!r}) "
                f"- children={len(self.children)!r}")


class JobTree(Tree):
    """Builds a hierarchical tree structure from a list of GridMarketsJob."""

    def __init__(self, jobs):
        """Initialize the JobTree with a root node and build the tree structure.

        Args:
            jobs (iterable[GridMarketsJob]): List of GridMarketsJob to organize into a tree.
        """
        self._root = JobTreeNode("Root", tree=self)
        self._buildTree(jobs)

    @property
    def root(self):
        """The root node of the tree.

        Returns:
            JobTreeNode: The root node of the tree.
        """
        return self._root

    def _buildTree(self, jobs):
        """Builds a tree structure from the given jobs list.

        Args:
            jobs (iterable[GridMarketsJob]): List of jobs to organize into a tree structure.
        """
        for job in jobs:
            job_details_table = job_dependencies.JobDetailsTable(job)
            new_node = JobTreeNode(job.name, parent=self.root, tree=self, job_details_table=job_details_table)
            self.root.addChild(new_node)

    def getNumOfJobs(self):
        """Get the total number of jobs in the tree.

        Returns:
            int: The number of jobs in the tree.
        """
        return len(self.root.children)
