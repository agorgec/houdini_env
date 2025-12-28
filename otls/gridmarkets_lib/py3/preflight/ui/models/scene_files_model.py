import contextlib
from pathlib import Path

import constants
from preflight import utils
from preflight.ui import icons as ui_icons
from preflight.ui import ui_constants
from preflight.ui.qt import QtCore
from preflight.ui.qt import QtGui


class FileTreeModel(QtCore.QAbstractItemModel):
    """QAbstractItemModel implementation for the preflight file tree."""
    ROW_SIZE = QtCore.QSize(1, 20)

    def __init__(self, file_tree, parent=None):
        """Initialize the FileTreeModel.

        Args:
            file_tree (preflight.models.file_tree.FileTree): The file tree structure.
            parent (QtCore.QObject, optional): The parent object. Defaults to None.
        """
        super().__init__(parent)
        self.file_tree = file_tree
        self.root = self.file_tree.root

    def columnCount(self, parent=QtCore.QModelIndex()):
        return len(ui_constants.FILE_HEADERS)

    def headerColumn(self, header):
        try:
            return ui_constants.FILE_HEADERS.index(header)
        except ValueError:
            return -1

    def data(self, index, role):
        if not index.isValid():
            return
        data = None

        if role == QtCore.Qt.ItemDataRole.DisplayRole or role == QtCore.Qt.ItemDataRole.EditRole:
            if index.column() not in (
                self.headerColumn(ui_constants.FILE_HEADER_UPLOAD),
                self.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD),
            ):
                item = self.getItem(index)
                if index.column() == self.headerColumn(ui_constants.FILE_HEADER_LOCAL):
                    data = item.displayName
                elif index.column() == self.headerColumn(ui_constants.FILE_HEADER_SIZE):
                    if not item.isDir:
                        data = utils.sizeof_fmt(item.size) if item.anyExists else "-"
                elif index.column() == self.headerColumn(ui_constants.FILE_HEADER_UPLOAD):
                    data = item.upload
                else:
                    data = f"Unknown column: {index.column()}"

        elif role == QtCore.Qt.ItemDataRole.CheckStateRole:
            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_UPLOAD):
                item = self.getItem(index)
                if item.upload:
                    data = QtCore.Qt.CheckState.Checked
                else:
                    data = QtCore.Qt.CheckState.Unchecked

            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD):
                item = self.getItem(index)
                if item.download:
                    data = QtCore.Qt.CheckState.Checked
                else:
                    data = QtCore.Qt.CheckState.Unchecked

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_LOCAL):
                item = self.getItem(index)
                data = self.getTooltip(item)

        elif role == QtCore.Qt.ItemDataRole.DecorationRole:
            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_LOCAL):
                item = self.getItem(index)

                if item.isDir:
                    if item.extra:
                        icon = "directory_extra"
                    else:
                        icon = "folder"
                else:
                    if item.extra:
                        icon = "file_extra"
                    else:
                        icon = Path(item.path).suffix.lstrip('.')
                data = ui_icons.getFileIcon(icon, is_seq=item.is_seq)

        elif role == QtCore.Qt.ItemDataRole.SizeHintRole:
            data = FileTreeModel.ROW_SIZE

        elif role == QtCore.Qt.ItemDataRole.ForegroundRole:
            data = None
            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_LOCAL):
                item = self.getItem(index)
                data = self.getColor(item)

        elif role == QtCore.Qt.ItemDataRole.BackgroundRole:
            item = self.getItem(index)
            if item.path.startswith(constants.PREFLIGHT.forbidden_linux_paths):
                return QtGui.QBrush(QtGui.QColor(255,0,0), QtCore.Qt.BrushStyle.BDiagPattern)

        return data

    def setData(self, index, value, role):
        with contextlib.suppress(Exception):
            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_UPLOAD):
                if role == QtCore.Qt.ItemDataRole.CheckStateRole:
                    index.internalPointer().toggleUpload()
                    self.emitDataChanged(index, [role])
                    return True

            if index.column() == self.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD):
                if role == QtCore.Qt.ItemDataRole.CheckStateRole:
                    index.internalPointer().toggleDownload()
                    self.emitDataChanged(index, [role])
                    return True

        return False

    def flags(self, index):
        if not index.isValid():
            return QtCore.Qt.ItemFlag.NoItemFlags

        if index.column() in (
            self.headerColumn(ui_constants.FILE_HEADER_UPLOAD),
            self.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD),
        ):
            item = self.getItem(index)
            if item.isHip and not item.extra:
                return QtCore.Qt.ItemFlag.NoItemFlags
            return QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable | QtCore.Qt.ItemFlag.ItemIsUserCheckable

        return QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable

    def getItem(self, index):
        if index.isValid():
            item = index.internalPointer()
            if item:
                return item
        return self.root

    def headerData(self, section, orientation, role):
        if section == self.headerColumn(ui_constants.FILE_HEADER_LOCAL):
            if role == QtCore.Qt.ItemDataRole.DecorationRole:
                return ui_icons.getActionIcon("info")
            elif role == QtCore.Qt.ItemDataRole.DisplayRole:
                return ui_constants.FILE_HEADERS[section]
            elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
                return "The list of local asset files and output files related to your current scene."

        elif section == self.headerColumn(ui_constants.FILE_HEADER_UPLOAD):
            if role == QtCore.Qt.ItemDataRole.DecorationRole:
                return ui_icons.getActionIcon("upload")
            elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
                return ui_constants.FILE_HEADER_DESCRIPTION[ui_constants.FILE_HEADERS[section]]

        elif section == self.headerColumn(ui_constants.FILE_HEADER_DOWNLOAD):
            if role == QtCore.Qt.ItemDataRole.DecorationRole:
                return ui_icons.getActionIcon("download")
            elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
                return ui_constants.FILE_HEADER_DESCRIPTION[ui_constants.FILE_HEADERS[section]]

        elif role == QtCore.Qt.ItemDataRole.DisplayRole:
            return ui_constants.FILE_HEADERS[section]

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return ui_constants.FILE_HEADER_DESCRIPTION[ui_constants.FILE_HEADERS[section]]

        return None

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

    def emitDataChanged(self, index, roles=None):
        if not index.isValid():
            return  # Avoid emitting dataChanged with an invalid index
        self.dataChanged.emit(index, index, roles or [])

    def getColor(self, item):
        """Determine the color for the given file tree item based on its properties.

        Args:
            item (preflight.models.file_tree.FileTreeNode): The file tree item for which to determine the color.

        Returns:
            QColor: The color representing the state of the file tree item.
        """
        if not item.tree.uploadFiles:
            return ui_constants.COLOR_DISABLE[0]

        if not item.isDir:
            color = ui_constants.COLOR_SUCCESS[item.upload]

            if item.extra:
                color = ui_constants.COLOR_EXTRA[item.upload]

            if item.isHda:
                color = ui_constants.COLOR_HDA[item.upload]

            if item.isHip:
                if item.upload:
                    color = ui_constants.COLOR_SUCCESS[1]
                else:
                    if item.extra:
                        color = ui_constants.COLOR_SUCCESS[0]
                    else:
                        color = ui_constants.COLOR_WARN[1]

            if not item.exists:
                if item.upload:
                    color = ui_constants.COLOR_FAIL[1]
                else:
                    color = ui_constants.COLOR_DISABLE[1]

                if item.anyExists:
                    color = ui_constants.COLOR_WARN[1]

        else:
            color = ui_constants.COLOR_SUCCESS[item.upload]

        return color

    def getTooltip(self, item):
        """Generate a tooltip for the given file tree item.

        Args:
            item (preflight.models.file_tree.FileTreeNode): The file tree item for which to generate the tooltip.

        Returns:
            str: The generated tooltip text.
        """
        tooltip = [f"Local: {item.path}"]

        status_messages = utils.getAssetStatusMessages(item)

        if status_messages:
            tooltip.append(" ")
            for status_category in reversed(sorted(status_messages.keys())):
                messages = status_messages.get(status_category)
                for _, status_message in messages:
                    tooltip.append(status_message)

        return "\n".join(tooltip)


class FileDetailsModel(QtCore.QAbstractTableModel):
    """QAbstractTableModel implementation for the preflight file details table."""

    def __init__(self, file_tree_node=None, parent=None):
        """Initialize the FileDetailsModel.

        Args:
            file_tree_node (preflight.models.file_tree.FileTreeNode, optional): The file tree node whose details are
                represented. Defaults to None.
            parent (QtCore.QObject, optional): The parent object. Defaults to None.
        """
        super().__init__(parent)
        self.file_tree_node = file_tree_node
        self.header = ["Selected Upload Files"]

    def loadNode(self, file_tree_node):
        """Load the specified file tree node into the model and emits a signal.

        Args:
            file_tree_node (preflight.models.file_tree.FileTreeNode): The file tree node to be loaded.
        """
        self.layoutAboutToBeChanged.emit()
        self.file_tree_node = file_tree_node
        self.layoutChanged.emit()

    def rowCount(self, parent=QtCore.QModelIndex()):
        if not self.file_tree_node:
            return 0
        return len(self.file_tree_node.getUploadFiles())

    def columnCount(self, parent=QtCore.QModelIndex()):
        return len(self.header)

    def data(self, index, role):
        if not index.isValid():
            return None

        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            item = self.file_tree_node.getUploadFiles()[index.row()]
            return item.name

        elif role == QtCore.Qt.ItemDataRole.DecorationRole:
            item = self.file_tree_node.getUploadFiles()[index.row()]
            if self.file_tree_node.isHip:
                icon = "hip"
            elif self.file_tree_node.isHda:
                icon = "hda"
            elif self.file_tree_node.extra:
                icon = "file_extra"
            else:
                icon = Path(item.path).suffix.lstrip('.')

            return ui_icons.getFileIcon(icon)

        elif role == QtCore.Qt.ItemDataRole.ForegroundRole:
            item = self.file_tree_node.getUploadFiles()[index.row()]
            return self.getColor(item)

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            item = self.file_tree_node.getUploadFiles()[index.row()]
            return self.getTooltip(item)

    def headerData(self, col, orientation, role):
        if role == QtCore.Qt.ItemDataRole.DisplayRole or role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return self.header[col]

    def getColor(self, item):
        """Determine the color for the given file tree item based on its properties.

        Args:
            item (preflight.models.file_tree.FileTreeNode): The file tree item for which to determine the color.

        Returns:
            QColor: The color representing the state of the file tree item.
        """
        if not self.file_tree_node.tree.uploadFiles:
            return ui_constants.COLOR_DISABLE[0]

        if self.file_tree_node.upload:
            color = ui_constants.COLOR_SUCCESS[1]
        else:
            color = ui_constants.COLOR_SUCCESS[0]

        if not item.exists:
            color = ui_constants.COLOR_FAIL[1]

        return color

    def getTooltip(self, item):
        """Generate a tooltip for the given file details item.

        Args:
            item (preflight.models.file_dependencies.FileCache): The file cache for which to generate the tooltip.

        Returns:
            str: The generated tooltip text.
        """
        tooltip = [f"Local: {item.path}", ""]

        if item.exists:
            tooltip.append(f"Size: {utils.sizeof_fmt(item.size)}")
            tooltip.append(f"Modify: {item.modified}")
        else:
            tooltip.append("File does not exist locally.")

        return "\n".join(tooltip)


class FileParmModel(QtCore.QAbstractTableModel):
    """QAbstractTableModel implementation for the preflight file parameter references table."""

    def __init__(self, parent=None):
        """Initialize the FileParmModel.

        Args:
            parent (QtCore.QObject, optional): The parent object. Defaults to None.
        """
        super().__init__(parent)
        self.file_tree_node = None
        self.header = ["Parameter References"]

    def loadNode(self, file_tree_node):
        """Load the specified file tree node into the model and emits a signal.

        Args:
            file_tree_node (preflight.models.file_tree.FileTreeNode): The file tree node to be loaded.
        """
        self.layoutAboutToBeChanged.emit()
        self.file_tree_node = file_tree_node
        self.layoutChanged.emit()

    def rowCount(self, parent):
        if not self.file_tree_node:
            return 0
        elif self.file_tree_node.isDir:
            return 0
        elif self.file_tree_node.ref_parms is None:
            return 1
        else:
            return min(10, len(self.file_tree_node.ref_parms))

    def columnCount(self, parent):
        return len(self.header)

    def index(self, row, column, parent=QtCore.QModelIndex()):
        if self.hasIndex(row, column, parent):
            return self.createIndex(row, column)
        return QtCore.QModelIndex()

    def parent(self, index):
        return QtCore.QModelIndex()

    def data(self, index, role):
        if not index.isValid():
            return None

        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            if self.file_tree_node.isHip and not self.file_tree_node.extra:
                display = "Scene File"
            elif self.file_tree_node.isHda:
                display = "Digital Asset"
            elif self.file_tree_node.extra:
                display = "Extra File"
            else:
                if self.file_tree_node.ref_parms:
                    parm = self.file_tree_node.ref_parms[index.row()]
                    try:
                        display = parm.path()
                    except AttributeError:
                        display = ""
                else:
                    display = ""
            return display

        elif role == QtCore.Qt.ItemDataRole.DecorationRole:
            if self.file_tree_node.isHip:
                icon = ui_icons.getFileIcon("hip")
            elif self.file_tree_node.isHda:
                icon = ui_icons.getFileIcon("hda")
            elif self.file_tree_node.extra:
                icon = ui_icons.getFileIcon("file_extra")
            else:
                if self.file_tree_node.ref_parms:
                    parm = self.file_tree_node.ref_parms[index.row()]
                    icon = ui_icons.getLanguageIcon(utils.getParmLanguage(parm))
                else:
                    icon = None
            return icon

        elif role == QtCore.Qt.ItemDataRole.ForegroundRole:
            return self.getColor(index)

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return self.getTooltip(index)

    def headerData(self, col, orientation, role):
        if role == QtCore.Qt.ItemDataRole.DisplayRole or role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return self.header[col]

    def getColor(self, index):
        """Determine the color for the given file tree item based on its properties.

        Args:
            index (QtCore.QModelIndex): The index of the item.

        Returns:
            QColor: The color representing the state of the file tree item.
        """
        if not self.file_tree_node.tree.uploadFiles:
            return ui_constants.COLOR_DISABLE[0]

        color = ui_constants.COLOR_SUCCESS[self.file_tree_node.upload]
        return color

    def getTooltip(self, index):
        """Generate a tooltip for the given file parameter reference item.

        Args:
            index (QtCore.QModelIndex): The index of the item.

        Returns:
            str: The generated tooltip text.
        """
        tooltip = []

        if self.file_tree_node.isHda:
            if tooltip:
                tooltip.append(" ")
            tooltip.append("This is a digital asset referenced by the scene.")

        if self.file_tree_node.isHip:
            if tooltip:
                tooltip.append(" ")
            tooltip.append("This is the scene file.")

        if self.file_tree_node.extra:
            if tooltip:
                tooltip.append(" ")
            tooltip.append("This file was manually added.")

        if tooltip:
            tooltip.append(" ")
        if self.file_tree_node.ref_parms:
            parm = self.file_tree_node.ref_parms[index.row()]
            tooltip.append("Referencing Nodes:")
            tooltip.append(f"{parm.node().path()}")

        return "\n".join(tooltip)
