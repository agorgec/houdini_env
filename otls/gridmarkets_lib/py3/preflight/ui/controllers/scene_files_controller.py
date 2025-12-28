from preflight import utils
from preflight.ui import ui_constants
from preflight.ui.qt import QtCore


class FileTreeController(QtCore.QObject):
    """Controller for managing the file tree view.

    This class handles the interaction between the local and remote file tree views,
    including setting up the views, connecting signals, and handling events such as
    clicking, expanding, and collapsing items.

    Attributes:
        local_view (QTreeView): The local file tree view.
        remote_view (QTreeView): The remote file tree view.
        model (QAbstractItemModel): The model representing the file tree data.
    """
    item_clicked = QtCore.Signal(object)

    def __init__(self, local_view, remote_view, model):
        """Initialize the FileTreeController.

        This constructor sets up the local and remote file tree views, assigns the model,
        and calls methods to set up the views and connect signals.

        Args:
            local_view (QTreeView): The local file tree view.
            remote_view (QTreeView): The remote file tree view.
            model (QAbstractItemModel): The model representing the file tree data.
        """
        super().__init__()
        self.local_view = local_view
        self.remote_view = remote_view
        self.model = model
        self.setupLocalView()
        self.setupRemoteView()
        self.connectSignals()

    def setupLocalView(self):
        """Set up the local view for the file tree."""
        self.local_view.setModel(self.model)
        self.local_view.hideColumn(self.model.headerColumn(ui_constants.FILE_HEADER_SIZE))
        self.local_view.hideColumn(self.model.headerColumn(ui_constants.FILE_HEADER_UPLOAD))
        self.local_view.hideColumn(self.model.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD))
        self.local_view.hideColumn(self.model.headerColumn(ui_constants.FILE_HEADER_IGNORE))
        self.local_view.setUniformRowHeights(True)
        self.local_view.expandAll()
        self.local_view.show()

        self.local_view.setVerticalScrollBar(self.remote_view.verticalScrollBar())

    def setupRemoteView(self):
        """Set up the remote view for the file tree."""
        self.remote_view.setModel(self.model)
        self.remote_view.hideColumn(self.model.headerColumn(ui_constants.FILE_HEADER_LOCAL))
        self.remote_view.setColumnWidth(self.model.headerColumn(ui_constants.FILE_HEADER_SIZE), 70)
        self.remote_view.setColumnWidth(self.model.headerColumn(ui_constants.FILE_HEADER_UPLOAD), 30)
        self.remote_view.setColumnWidth(self.model.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD),30)
        self.remote_view.setColumnWidth(self.model.headerColumn(ui_constants.FILE_HEADER_IGNORE), 30)
        self.remote_view.setUniformRowHeights(True)
        self.remote_view.expandAll()
        self.remote_view.show()

    def connectSignals(self):
        """Connect signals to their respective slots.

        This method connects various signals from the local and remote views to
        their corresponding slots to handle events such as scrolling, clicking,
        expanding, and collapsing items in the file tree.
        """
        self.local_view.clicked.connect(self.clickFile)
        self.local_view.expanded.connect(self.expandFile)
        self.local_view.collapsed.connect(self.collapseFile)

        self.remote_view.clicked.connect(self.clickFile)
        self.remote_view.expanded.connect(self.expandFile)
        self.remote_view.collapsed.connect(self.collapseFile)

    def refreshFileTree(self, index=None):
        """Refresh the file tree view.

        This method resets the model and refreshes the file tree view. It optionally
        sets the current index for both the local and remote views.

        Args:
            index (QModelIndex, optional): The index to set as the current index after
                refreshing the file tree. Defaults to None.
        """
        self.model.beginResetModel()
        self.model.endResetModel()

        self.resetExpand()
        if index is not None:
            self.local_view.setCurrentIndex(index)
            self.remote_view.setCurrentIndex(index)

    def resetExpand(self, index=None, expand=None):
        """Recursively expands or collapses all items in the tree.

        This method starts from the given index (or the root index if none is provided)
        and recursively sets the expand/collapse state for all child items.

        Args:
            index (QModelIndex, optional): The starting index for the operation. Defaults to None.
            expand (bool, optional): The expand/collapse state to set. If None, the state is determined
                based on the current state of the index. Defaults to None.
        """
        if index is None:
            # Start from the root index
            index = self.model.index(0, 0)

        if not index.isValid():
            return

        # Determine the expand/collapse state if not provided
        expand_orig = expand
        if expand is None:
            expand = index.internalPointer().expanded

        # Expand or collapse the current index
        self.local_view.setExpanded(index, expand)
        self.remote_view.setExpanded(index, expand)

        # Recursively process all children of the current index
        child_count = self.model.rowCount(index)
        for row in range(child_count):
            child_index = self.model.index(row, 0, index)
            self.resetExpand(child_index, expand_orig)

    def clickFile(self, index=None):
        """Handle the file click event in the tree.

        This method sets the current index for both the local and remote views
        and emits the item_clicked signal.

        Args:
            index (QModelIndex, optional): The index of the clicked file. Defaults to None.
        """
        if not index:
            index = self.local_view.currentIndex()

        self.local_view.setCurrentIndex(index)
        self.remote_view.setCurrentIndex(index)
        self.item_clicked.emit(index)

    def expandFile(self, index):
        """Expand the file item in the tree view.

        This method sets the expanded state of the given index to True for both
        the local and remote views. It also updates the internal expanded state
        of the model.

        Args:
            index (QModelIndex): The index of the file item to expand.
        """
        self.local_view.setExpanded(index, True)
        self.remote_view.setExpanded(index, True)

        if index.isValid():
            index.internalPointer().expanded = True

    def collapseFile(self, index):
        """Collapse the file item in the tree view.

        This method sets the expanded state of the given index to False for both
        the local and remote views. It also updates the internal expanded state
        of the model.

        Args:
            index (QModelIndex): The index of the file item to collapse.
        """
        self.local_view.setExpanded(index, False)
        self.remote_view.setExpanded(index, False)

        if index.isValid():
            index.internalPointer().expanded = False


class FileDetailsController(QtCore.QObject):
    """Controller for managing the preflight file details table view."""

    def __init__(self, view, model):
        """Initialize the FileDetailsController.

        Args:
            view (QTableView): The view for displaying file details.
            model (QAbstractItemModel): The model representing the file details data.
        """
        super().__init__()
        self.view = view
        self.model = model
        self.setupView()

    def setupView(self):
        """Set up the view for displaying file details."""
        self.view.setModel(self.model)
        self.view.show()


class FileParmController(QtCore.QObject):
    """Controller for managing the preflight file parameter view."""

    def __init__(self, view, model):
        """Initialize the FileParmController.

        Args:
            view (QTableView): The view for displaying file parameters.
            model (QAbstractItemModel): The model representing the file parameters data.
        """
        super().__init__()
        self.view = view
        self.model = model
        self.setupView()
        self.connectSignals()

    def setupView(self):
        """Set up the view for displaying file parameters."""
        self.view.setModel(self.model)
        self.view.show()

    def connectSignals(self):
        """Connect signals to their respective slots."""
        self.view.clicked.connect(self.clickParm)

    def clickParm(self, index):
        """Handle the parameter click event in the view.

        This method sets the current index for the view, clears the selection,
        and selects the clicked parameter. It then opens the network editor
        and selects the corresponding node.

        Args:
            index (QModelIndex): The index of the clicked parameter.
        """
        if not index:
            index = self.view.currentIndex()

        selection_model = self.view.selectionModel()
        selection_model.clearSelection()

        if index.isValid():
            ref_parms = self.model.file_tree_node.ref_parms
            if not ref_parms:
                return
            self.view.currentIndex = index
            selection_model.select(index, QtCore.QItemSelectionModel.SelectionFlag.Select)
            parm = ref_parms[index.row()]
            if not parm:
                return
            node = parm.node()

            # Open the network editor and select the node
            utils.navigateToNode(node)
