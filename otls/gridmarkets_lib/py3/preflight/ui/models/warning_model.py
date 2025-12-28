from preflight.ui import icons as ui_icons
from preflight.ui.qt import QtCore


class PreflightWarningModel(QtCore.QAbstractListModel):
    """QAbstractListModel implementation for preflight warnings"""

    def __init__(self, warnings=None):
        """Initialize the model with a list of warnings.

        Args:
            warnings (list[dict]): A list of serialized warnings to display in the model.
        """
        super().__init__()
        self.warnings = sorted(warnings or [], key=lambda w: w["level"])  # Sort by level

    def rowCount(self, parent=QtCore.QModelIndex()):
        return len(self.warnings)

    def data(self, index, role):
        if not index.isValid():
            return None
        warning = self.warnings[index.row()]

        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            return f"{warning['type'].name}: {warning['source'].path()}"
        elif role == QtCore.Qt.ItemDataRole.DecorationRole:
            if warning["level"] == 0:
                return ui_icons.getActionIcon("error")
            elif warning["level"] == 1:
                return ui_icons.getActionIcon("warning")
            else:
                return ui_icons.getActionIcon("info")
        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return "Double-click to navigate to problem node."
        return None

    def getMessage(self, index):
        if 0 <= index.row() < len(self.warnings):
            return self.warnings[index.row()]["message"]
        return ""
