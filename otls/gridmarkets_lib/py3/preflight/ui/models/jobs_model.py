from preflight.ui import icons as ui_icons
from preflight.ui import ui_constants
from preflight.ui.qt import QtCore


class JobTreeModel(QtCore.QAbstractItemModel):
    """QAbstractItemModel implementation for the preflight job tree."""

    def __init__(self, job_tree=None, parent=None):
        """Initialize the JobTreeModel instance.

        Args:
            job_tree (preflight.models.job_tree.JobTree, optional): The job tree to be used by the model. Defaults to None.
            parent (QObject, optional): The parent object. Defaults to None.
        """
        super().__init__(parent)
        self.job_tree = job_tree
        self.root = self.job_tree.root

    def columnCount(self, parent=QtCore.QModelIndex()):
        return 1

    def data(self, index, role=QtCore.Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        data = None
        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            item = self.getItem(index)
            data = item.displayName

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            item = self.getItem(index)
            data = item.path

        elif role == QtCore.Qt.ItemDataRole.DecorationRole:
            item = self.getItem(index)
            data = ui_icons.getNodeIcon(item.node)

        return data

    def flags(self, index):
        if not index.isValid():
            return QtCore.Qt.ItemFlag.NoItemFlags

        return QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable

    def getItem(self, index):
        if index.isValid():
            item = index.internalPointer()
            if item:
                return item

        return self.root

    def headerData(self, section, orientation, role=QtCore.Qt.ItemDataRole.DisplayRole):
        if role == QtCore.Qt.ItemDataRole.DisplayRole or role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return "ROP Name"

    def index(self, row, column, parent=QtCore.QModelIndex()):
        if parent.isValid() and parent.column() != 0:
            return QtCore.QModelIndex()

        parentItem = self.getItem(parent)
        if row >= parentItem.childCount():
            return QtCore.QModelIndex()

        childItem = parentItem.child(row)
        if childItem:
            return self.createIndex(row, column, childItem)
        else:
            return QtCore.QModelIndex()

    def parent(self, index):
        if not index.isValid():
            return QtCore.QModelIndex()

        # Get the child item from the index
        childItem = self.getItem(index)
        if not childItem:
            return QtCore.QModelIndex()

        # Get the parent item of the child
        parentItem = childItem.parent
        if not parentItem:
            return QtCore.QModelIndex()

        # If the parent is the root, return an invalid index
        if parentItem == self.root:
            return QtCore.QModelIndex()

        # Create and return the index for the parent
        try:
            return self.createIndex(parentItem.row(), 0, parentItem)
        except ValueError:
            return QtCore.QModelIndex()

    def rowCount(self, parent=QtCore.QModelIndex()):
        parentItem = self.getItem(parent)
        return parentItem.childCount()


class JobDetailsModel(QtCore.QAbstractTableModel):
    """QAbstractTableModel implementation for the preflight job details table."""
    HEADER_SETTING = "Setting"
    HEADER_VALUE = "Value"

    def __init__(self, job_tree_node=None, parent=None):
        """Initialize the JobDetailsModel instance.

        Args:
            job_tree_node (preflight.models.job_tree.JobTreeNode, optional): The job tree node to be used by the model. Defaults to None.
            parent (QObject, optional): The parent object. Defaults to None.
        """
        super().__init__(parent)
        self.job_tree_node = job_tree_node
        self.header = [self.HEADER_SETTING, self.HEADER_VALUE]
        self.loadNode(self.job_tree_node)

    def loadNode(self, job_tree_node):
        """Load the job tree node and emit the layout change signals.

        Args:
            job_tree_node (preflight.models.job_tree.JobTreeNode): The job tree node to be loaded.
        """
        self.layoutAboutToBeChanged.emit()
        self.job_tree_node = job_tree_node
        self.layoutChanged.emit()

    def rowCount(self, parent):
        if self.job_tree_node is None:
            return 0
        return self.job_tree_node.job_details_table.numAttributes()

    def columnCount(self, parent):
        return len(self.header)

    def data(self, index, role):
        if not index.isValid() or self.job_tree_node is None:
            return None

        job_table = self.job_tree_node.job_details_table

        if role == QtCore.Qt.ItemDataRole.DisplayRole or role == QtCore.Qt.ItemDataRole.EditRole:
            return job_table.getValue(index.row(), index.column())

        elif role == QtCore.Qt.ItemDataRole.ForegroundRole and index.column() == 1:
            value = job_table.getValue(index.row(), 1)
            name = job_table.getValue(index.row(), 0)
            if name in ["Download Output", "Simulation"]:
                if not value:
                    return ui_constants.COLOR_FAIL[1]
                elif value:
                    return ui_constants.COLOR_SUCCESS[1]
                else:
                    return ui_constants.COLOR_WARN[1]

        elif role == QtCore.Qt.ItemDataRole.DecorationRole and index.column() == 1:
            if self.flags(index) & QtCore.Qt.ItemFlag.ItemIsEditable:
                return ui_icons.getActionIcon("unlocked")
            return ui_icons.getActionIcon("locked")

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole and index.column() == 1:
            name = job_table.getValue(index.row(), 0)
            if name == "Output Path":
                value = job_table.getValue(index.row(), 1)
                return "\n".join(value.split(ui_constants.LIST_STRING_SEPARATOR))

        return None

    def flags(self, index):
        if not index.isValid() or self.job_tree_node is None:
            return QtCore.Qt.ItemFlag.NoItemFlags

        # only cells in the "Value" column can be editable
        if index.column() != self.header.index(self.HEADER_VALUE):
            return QtCore.Qt.ItemFlag.NoItemFlags

        # only editable job details can be selected and edited
        job_table = self.job_tree_node.job_details_table
        is_editable = job_table.isEditable(index.row(), index.column())
        if job_table is not None and is_editable:
            name = job_table.getValue(index.row(), 0)
            if name == "Machine Type":
                # if the job has no machine types do not make it selectable
                value = job_table.getValue(index.row(), 1)
                if not value:
                    return QtCore.Qt.ItemFlag.NoItemFlags

            return QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable | QtCore.Qt.ItemFlag.ItemIsEditable

        return QtCore.Qt.ItemFlag.NoItemFlags

    def setData(self, index, value, role):
        if not index.isValid() or self.job_tree_node is None:
            return False

        if index.isValid() and index.column() == 1 and role == QtCore.Qt.ItemDataRole.EditRole:
            job_table = self.job_tree_node.job_details_table
            is_editable = job_table.isEditable(index.row(), index.column())
            if is_editable:
                job_table.setValue(index.row(), value)
                self.emitDataChanged(index=index, roles=[role])
                return True
        return False

    def headerData(self, col, orientation, role):
        if role == QtCore.Qt.ItemDataRole.DisplayRole or role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return self.header[col]
        return None

    def emitDataChanged(self, index=QtCore.QModelIndex(), roles=None):
        if not index.isValid():
            return  # Avoid emitting dataChanged with an invalid index
        self.dataChanged.emit(index, index, roles or [])
