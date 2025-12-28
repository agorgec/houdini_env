from preflight.ui import icons as ui_icons
from preflight.ui.qt import QtCore


class EnvironmentVariablesModel(QtCore.QAbstractTableModel):
    """QAbstractTableModel implementation for the preflight env var table."""

    def __init__(self, env_vars, parent=None):
        """Initialize the EnvironmentVariablesModel instance.

        Args:
            env_vars (preflight.models.env_vars.GridMarketsEnvVars): A dictionary of environment variables.
            parent (QObject, optional): The parent object. Defaults to None.
        """
        super().__init__(parent)
        self.env_vars = env_vars
        self.path = None
        self.variables = None
        self.headers = ["Environment Variables"]

    def load(self, path=None):
        """Load environment variables that match a specified path.

        Args:
            path (str, None): The path to load the environment variable values from.
        """
        self.layoutAboutToBeChanged.emit()
        self.path = path
        self.variables = self.env_vars.getVarsFromPath(path)
        self.layoutChanged.emit()

    def reset(self):
        """Reset the environment variables model."""
        self.load(None)

    def rowCount(self, parent):
        if not self.variables:
            return 0
        return len(self.variables)

    def columnCount(self, parent):
        return len(self.headers)

    def data(self, index, role):
        if not index.isValid():
            return None

        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            return self.variables[index.row()]

        elif role == QtCore.Qt.ItemDataRole.DecorationRole:
            return ui_icons.getActionIcon("locked")

        return None

    def flags(self, index):
        if not index.isValid():
            return QtCore.Qt.NoItemFlags

        return QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable

    def headerData(self, section, orientation, role=QtCore.Qt.ItemDataRole.DisplayRole):
        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            return self.headers[section]

        elif role == QtCore.Qt.ItemDataRole.ToolTipRole:
            return ""

        return None
