from pathlib import Path

import constants
from preflight import utils
from preflight.models import file_dependencies
from preflight.models.tree import Tree
from preflight.models.tree import TreeNode
from preflight.utils import logger


class FileTreeNode(TreeNode):
    """Represents a single node in the file tree."""

    def __init__(self, name, parent=None, tree=None, display_name=None, path="", asset=None):
        """Initialize a FileTreeNode instance. It can be a directory or a file (asset). In case it's a file, an
        asset object is provided.

        Args:
            name (str): The name of the node.
            parent (FileTreeNode, optional): The parent node. Defaults to None.
            tree (FileTree, optional): The tree object that the node belongs to. Defaults to None.
            display_name (str, optional): The display name of the node. Defaults to None.
            path (str, optional): The file path associated with the node. Defaults to an empty string.
            asset (GridMarketsAsset, optional): Asset object containing more information about the file.
        """
        super(FileTreeNode, self).__init__(name, parent, tree, display_name)
        self._path = Path(path) if path else None
        self.asset = asset
        self.is_seq = self.asset.is_seq if self.asset else False

        self._upload = False
        self._download = False
        self._extra = False
        self.attribs_to_merge = ["jobs", "ref_parms"]

    @property
    def displayName(self):
        """Return the display name of the node.

        Returns:
            str: The display name of the node.
        """
        return self._display_name.replace('\\', '')

    @displayName.setter
    def displayName(self, name):
        """Set the display name of the node."""
        self._display_name = name

    @property
    def upload(self):
        """Get the upload status of the node.

        Returns:
            bool: True if the node or its asset is marked for upload, False otherwise.
        """
        return self.asset.upload if self.asset else self._upload

    @upload.setter
    def upload(self, value):
        """Set the upload status of the node and propagate the value to the associated asset if it exists.

        Args:
            value (bool): The upload status to set.
        """
        # Prevent changing the upload status of the main hip file
        if self.isHip and not self.extra:
            return
        self._upload = value
        if self.asset:
            self.asset.upload = value

    @property
    def original_upload(self):
        """Get the original upload status of the node.

        Returns:
            bool: True if the node or its asset was marked for upload, False otherwise.
        """
        return self.asset.original_upload if self.asset else self.upload

    @property
    def download(self):
        """Get the download status of the node.

        Returns:
            bool: True if the node or its asset is marked for download, False otherwise.
        """
        return self.asset.download if self.asset else self._download

    @download.setter
    def download(self, value):
        """Set the download status of the node and propagate the value to the associated asset if it exists.

        Args:
            value (bool): The download status to set.
        """
        # Prevent changing the download status of the main hip file
        if self.isHip and not self.extra:
            return
        self._download = value
        if self.asset:
            self.asset.download = value\

    @property
    def original_download(self):
        """Get the original download status of the node.

        Returns:
            bool: True if the node or its asset was marked for download, False otherwise.
        """
        return self.asset.original_download if self.asset else self.download

    @property
    def extra(self):
        """Get the extra status of the node, extra meaning that the node was added manually by the user.

        Returns:
            bool: True if the node or its associated asset is marked as extra, False otherwise.
        """
        return self.asset.extra if self.asset else self._extra

    @extra.setter
    def extra(self, value):
        """Set the extra status of the node and propagate the value to the associated asset if it exists. Extra means
        that the node was added manually by the user.

        Args:
            value (bool): The extra status to set.
        """
        self._extra = value
        if self.asset:
            self.asset.extra = value

    @property
    def size(self):
        """Get the file size of the node's asset in bytes. Only returns the size if the node is a file.

        Returns:
            bytes or None: The total size of the asset, otherwise None if it's a directory.
        """
        return self.asset.totalSize() if self.asset else None

    @property
    def exists(self):
        """Check if the path of the node exists.

        For directories, it checks if the path exists locally.
        For files, it checks if all associated files in the asset exist.

        Returns:
            bool: True if the path exists, False otherwise.
        """
        if self.isDir:
            return self._path.exists()
        return self.asset.allFilesExist() if self.asset else False

    @property
    def anyExists(self):
        """Check if any of the paths of the node exists.

        For directories, it checks if the path exists locally.
        For files, it checks if any associated files in the asset  exist.

        Returns:
            bool: True if any part of the node exists, False otherwise.
        """
        if self.isDir:
            return self._path.exists()
        return self.asset.anyFilesExist() if self.asset else False

    @property
    def defaultFrameSpec(self):
        """Get the default frame specification of the node's asset.

        Returns:
            str or None: The default frame specification if the node is associated with an asset, otherwise None.
        """
        return self.asset.default_frame_spec if self.asset else None

    def getUploadFiles(self):
        """Get the list of files marked for upload.

        Returns:
            list[preflight.models.file_dependencies.FileCache]: A list of FileCaches to be uploaded if the node is
                associated with an asset, otherwise an empty list.
        """
        return self.asset.getUploadFiles() if self.asset else []

    def getDownloadFiles(self):
        """Get the list of files marked for download.

        Returns:
            list[preflight.models.file_dependencies.FileCache]: A list of files to be downloaded if the node is
                associated with an asset, otherwise an empty list.
        """
        return self.asset.getDownloadFiles() if self.asset else []

    @property
    def uploadFrameSpec(self):
        """Get the upload frame specification in string form of the node's asset.

        Returns:
            str or None: The upload frame specification if the node is associated with an asset, otherwise None.
        """
        return self.asset.uploadFrameSpec if self.asset else None

    @uploadFrameSpec.setter
    def uploadFrameSpec(self, frame_spec):
        """Set the upload frame specification in string form for the node's asset.
        Example frame spec "1-5,7,9-13"

        Args:
            frame_spec (str): The upload frame specification in string form to set.
        """
        if not self.asset:
            return
        self.asset.uploadFrameSpec = frame_spec

    @property
    def uploadFrameSpecIsDefault(self):
        """Check if the upload frame specification hasn't been set and is using the default value.

        Returns:
            bool or None: True if the upload frame specification is the default, otherwise False. Returns None if the
                node is not associated with an asset.
        """
        return self.asset.uploadFrameSpecIsDefault if self.asset else None

    @property
    def uploadFrames(self):
        """Get the upload frames of the node's asset.

        Returns:
            list[int] or None: The upload frames if the node is associated with an asset, otherwise None.
        """
        return self.asset.uploadFrames if self.asset else None

    @property
    def downloadFrameSpec(self):
        """Get the download frame specification in string form of the node's asset.

        Returns:
            str or None: The download frame specification if the node is associated with an asset, otherwise None.
        """
        return self.asset.downloadFrameSpec if self.asset else None

    @downloadFrameSpec.setter
    def downloadFrameSpec(self, frame_spec):
        """Set the download frame specification in string form for the node's asset.
        Example frame spec "1-5,7,9-13"

        Args:
            frame_spec (str): The download frame specification in string form to set.
        """
        if not self.asset:
            return
        self.asset.downloadFrameSpec = frame_spec

    @property
    def downloadFrameSpecIsDefault(self):
        """Check if the download frame specification hasn't been set and is using the default value.

        Returns:
            bool or None: True if the download frame specification is the default, otherwise None if the node is not
                associated with an asset.
        """
        return self.asset.downloadFrameSpecIsDefault if self.asset else None

    @property
    def downloadFrames(self):
        """Get the download frames of the node's asset.

        Returns:
            list or None: The download frames if the node is associated with an asset, otherwise None.
        """
        return self.asset.downloadFrames if self.asset else None

    @property
    def isDir(self):
        """We can't use pathlib to query if it's a dir because it might be a remote path
        and not exist locally yet. So if it has children, it's a dir.

        Returns:
            bool: True if the node is a directory, False otherwise.
        """
        return self.childCount() > 0

    @property
    def isHda(self):
        """Check if the node is an HDA (Houdini Digital Asset).

        Returns:
            bool: True if the node is an HDA, False otherwise.
        """
        if self.isDir:
            return False
        return self._path.suffix in [".hda", ".hdalc", ".hdanc", "otl"]

    @property
    def isHip(self):
        """Check if the node is a Houdini HIP file.

        Returns:
            bool: True if the node is a HIP file, False otherwise.
        """
        if self.isDir:
            return False
        return self._path.suffix in [".hip", ".hiplc", "hipnc"]

    @property
    def path(self):
        """Get the path of the node as a string.

        Returns:
            str: The path of the node as a string.
        """
        return self._path.as_posix() if self._path else ""

    @property
    def jobs(self):
        """Get the jobs associated with the node's asset.

        Returns:
            list[GridMarketsJob]: A list of jobs if the node is associated with an asset, otherwise an empty list.
        """
        return self.asset.jobs if self.asset else []

    @jobs.setter
    def jobs(self, value):
        """Set the jobs associated with the node's asset.

        Args:
            value (list[GridMarketsJob]): The jobs to set.
        """
        if self.asset:
            self.asset.jobs = value

    @property
    def ref_parms(self):
        """Get the reference parameters of the node's asset.

        Returns:
            list[hou.Parm]: A list of reference parameters if the node is associated with an asset, otherwise None.
        """
        return self.asset.ref_parms if self.asset else None

    def reset(self):
        """Reset the node's cached values."""
        if self.asset:
            self.asset.reset()

    def toggleUpload(self):
        """
        Toggle the upload status of the current node, its children, and its parents.

        This method performs the following actions:
        1. Toggles the upload status of the current node.
        2. Propagates the new upload status to all child nodes.
        3. Propagates the new upload status to all parent nodes.
        """
        # Toggle the current node
        self.upload = not self.upload

        # Toggle all children to match the current node
        self._toggleChildrenAttr("upload", self.upload)

        # Toggle all parents
        self._toggleParentAttr("upload", self.upload)

    def toggleDownload(self):
        """
        Toggle the download status of the current node, its children, and its parents.

        This method performs the following actions:
        1. Toggles the download status of the current node.
        2. Propagates the new download status to all child nodes.
        3. Propagates the new download status to all parent nodes.
        """
        # Toggle the current node
        self.download = not self.download

        # Toggle all children to match the current node
        self._toggleChildrenAttr("download", self.download)

        # Toggle all parents
        self._toggleParentAttr("download", self.download)

    def validateForbiddenLinuxPaths(self):
        """Check if the file path is in the list of forbidden Linux paths.

        Returns:
            bool: True if the file path is valid and is not in the list of forbidden Linux paths, False otherwise.
        """
        if self.path.startswith(constants.PREFLIGHT.forbidden_linux_paths):
            return False
        return True

    def validateBadCharacters(self):
        """Check if the asset file path contains any forbidden characters.

        Returns:
            bool: True if the file path is valid and does not contain any forbidden characters, False otherwise.
        """
        if self.asset:
            return self.asset.validateBadCharacters()
        return True

    def dumpUserSettings(self):
        """Dump the asset user settings of the current node.

        If the node is associated with an asset, this method returns the asset's user settigs.
        Otherwise, it returns an empty dictionary.

        Returns:
            dict: The asset user settings if the node is associated with an asset, otherwise an empty dictionary.
        """
        return self.asset.dumpUserSettings() if self.asset else {}

    def loadUserSettings(self, user_settings):
        """Load the user settings for the current node.

        Args:
            user_settings (dict): The user settings to load.
        """
        self.asset.loadUserSettings(user_settings) if self.asset else None

    def propagateUploadDownload(self):
        """Disables upload/download if all children have them disabled, otherwise enables them.

        This method performs the following actions:
        1. Recursively processes all child nodes to propagate the disable/enable status.
        2. Checks if all child nodes have upload/download disabled or enabled.
        3. If all child nodes have upload disabled, disables upload for the current node, otherwise enable it.
        4. If all child nodes have download disabled, disables download for the current node, otherwise enable it.
        """
        if not self.children:
            return  # Leaf nodes, nothing to propagate

        # Recursively process children
        for child in self.children:
            child.propagateUploadDownload()

        all_children_upload_disabled = all(not child.upload for child in self.children)
        all_children_download_disabled = all(not child.download for child in self.children)

        if all_children_upload_disabled:
            self.upload = False
        else:
            self.upload = True
        if all_children_download_disabled:
            self.download = False
        else:
            self.download = True

    def __lt__(self, other):
        """Compare this node with another node to determine their order.

        Directories are considered less than files. If both nodes are of the same type,
        their paths are compared in a case-insensitive manner.

        Args:
            other (FileTreeNode): The other node to compare with.

        Returns:
            bool: True if this node is considered less than the other node, False otherwise.
        """
        # Directories come before files
        if self.isDir and not other.isDir:
            return True
        if not self.isDir and other.isDir:
            return False

        return self.path.lower() < other.path.lower()

    def __repr__(self):
        return (f"FileTreeNode(name={self.name!r}, parent={self.parent!r}, tree={self.tree!r}, "
                f"display_name={self.displayName!r}, path={self.path!r}, asset={self.asset!r}) "
                f"- children={len(self.children)!r}")


class FileTree(Tree):
    """Builds a hierarchical tree structure from a list of GridMarketsAssets."""

    def __init__(self, assets):
        """Initialize the FileTree with a root node and build the tree structure.

        Args:
            assets (iterable[GridMarketsAsset]): List of GridMarketsAssets to organize into a tree.
        """
        self._root = FileTreeNode("Root", path="Root", tree=self)
        self._buildTree(assets)
        self.root.sortChildren()
        self._upload_files = True

    @property
    def root(self):
        """The root node of the tree.

        Returns:
            FileTreeNode: The root node of the tree.
        """
        return self._root

    def _buildTree(self, assets):
        """Builds a tree structure from the given assets list.

        Args:
            assets (iterable[GridMarketsAsset]): List of assets to organize into a tree structure.
        """
        for asset in assets:
            path = Path(asset.path)
            current_node = self.root
            for part in path.parts:
                # Check if the part already exists as a child
                existing_child = next((child for child in current_node.children if child.name == part), None)
                if existing_child:
                    current_node = existing_child
                else:
                    # Construct the new node's path relative to the current node
                    new_path = Path(current_node.path) / part if current_node.path else Path(part)
                    # If it's a directory
                    if part != path.name:
                        new_node = FileTreeNode(part, parent=current_node, path=new_path.as_posix(), tree=self)
                        new_node.upload = asset.upload
                        new_node.download = asset.download
                        new_node.extra = asset.extra
                    # If it's a file
                    else:
                        new_node = FileTreeNode(asset.name, parent=current_node, path=asset.path, asset=asset, tree=self)

                    current_node.addChild(new_node)

                    # Propagate the attributes upward
                    if new_node.upload:
                        self.updateParentAttributes(new_node, "upload", True)
                    if new_node.download:
                        self.updateParentAttributes(new_node, "download", True)
                    if not new_node.extra:
                        self.updateParentAttributes(new_node, "extra", False)

                    current_node = new_node

    def getLeafPaths(self):
        """
        Extract paths of all leaf nodes (nodes with no children).

        Returns:
            list[str]: List of paths corresponding to leaf nodes.
        """
        def _collectLeaves(node):
            if not node.children:  # Leaf node
                return [node.path]
            leaves = []
            for child in node.children:
                leaves.extend(_collectLeaves(child))
            return leaves

        return _collectLeaves(self.root)

    def totalUploadFiles(self):
        """Get the total number of files marked for upload in the tree.

        Returns:
            int: The total number of files marked for upload.
        """
        num_files = 0
        for node in self.getLeafNodes():
            if node.upload:
                num_files += len(node.getUploadFiles())
        return num_files

    def totalUploadSize(self):
        """Get the total size of files marked for upload in the tree.

        Returns:
            int: The total size of files marked for upload in bytes.
        """
        return sum(node.size for node in self.getLeafNodes() if node.upload and node.size)

    @property
    def uploadFiles(self):
        """Get the upload status of the tree.

        Returns:
            bool: True if the tree is marked for upload, False otherwise.
        """
        return self._upload_files

    @uploadFiles.setter
    def uploadFiles(self, value):
        """Set the upload status of the tree.

        Args:
            value (bool): The upload status to set.
        """
        self._upload_files = value

    def dumpUserSettings(self):
        """Dump the asset user settings of the current node.

        If the node is associated with an asset, this method returns the asset's user settings.
        Otherwise, it returns an empty dictionary.

        Returns:
            dict: The asset user settings if the node is associated with an asset, otherwise an empty dictionary.
        """
        leaf_nodes = self.getLeafNodes()
        return {node.path: node.dumpUserSettings() for node in leaf_nodes}

    def saveUserSettings(self, output_file):
        """Save the user settings of all the tree nodes to a json file.

        Args:
            output_file (Path, str): The path to the output file.
        """
        utils.saveConfig(type(self).__name__, self.dumpUserSettings(), output_file)

    def loadUserSettingsFromFile(self, input_file):
        """Load the user settings from a json file for the tree nodes.

        Args:
            input_file (Path, str): The path to the input file.
        """
        user_settings = utils.loadConfig(type(self).__name__, input_file)
        if not user_settings:
            return
        self.loadUserSettings(user_settings)

    def loadUserSettings(self, settings):
        """Load the user settings from a json file for the tree nodes.

        Args:
            settings (dict): The user settings to load.
        """
        for path in settings:
            node = self.findNode(Path(path).parts)
            if node:
                node.loadUserSettings(settings[path])
            # If the node doesn't exist, it either no longer exists in the scene or it was manually added.
            if not node:
                # If the node isn't marked as extra, then it was removed from the scene, so skip creating it.
                if not settings[path].get("extra", False):
                    continue
                assets = file_dependencies.createGMAssetsFromUnexpandedPaths([path], extra=True)
                new_tree = FileTree(assets)
                self.mergeWith(new_tree)
                node = self.findNode(Path(path).parts)
                node.loadUserSettings(settings[path])
        self.propagateUploadDownload()

    def propagateUploadDownload(self):
        """Disables upload/download for nodes that have all children disabled."""
        self.root.propagateUploadDownload()


def injectEnvVarsSuffixToNodes(file_tree, env_vars):
    """Inject (ENV) suffix to the file tree nodes whose path corresponds to an env var.

    Args:
        file_tree (FileTree): The file tree object containing file information.
        env_vars (preflight.models.env_vars.GridMarketsEnvVars): The environment variables to inject.
    """
    def injectEnvVarsToNode(node):
        suffix = " (ENV)"
        vars = env_vars.getVarsFromPath(node.path)
        if vars and suffix not in node.displayName:
            logger.debug(f"Injecting Env Var suffix '{suffix}' to node {node.path}")
            node.displayName += suffix
        for child in node.children:
            injectEnvVarsToNode(child)
    injectEnvVarsToNode(file_tree.root)
