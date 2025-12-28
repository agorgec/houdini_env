from preflight.ui.qt import QtCore


class EnvironmentVariablesController(QtCore.QObject):
    """Controller for managing the environment variables table view."""
    def __init__(self, view, model):
        """Initialize the EnvironmentVariablesController.

        Args:
            view (QTableView): The view for displaying environment variables.
            model (QAbstractItemModel): The model representing the environment variables data.
        """
        super().__init__()
        self.view = view
        self.model = model
        self.setupView()

    def setupView(self):
        """Set up the view for the env vars table."""
        self.view.setModel(self.model)
        self.view.show()

    def clearSelection(self):
        """Clear the selection in the view."""
        self.view.selectionModel().clearSelection()
