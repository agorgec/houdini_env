from preflight import utils
from preflight.utils import logger


class PreflightWarningController:
    """The controller for the Preflight Warning UI."""

    def __init__(self, view, model):
        """Initialize the PreflightWarningController.

        Args:
            view (preflight.ui.views.warning_view.PreflightWarningView): The view component of the MVC architecture.
            model (preflight.ui.models.main_model.PreflightWarningModel): The model component of the MVC architecture.
        """
        self.view = view
        self.model = model
        self.view.list_view.setModel(self.model)
        self.connectSignals()

    def connectSignals(self):
        """Connect signals to their respective slots."""
        self.view.list_view.clicked.connect(self.onItemClicked)
        self.view.list_view.doubleClicked.connect(self.onItemDoubleClicked)
        self.view.close_btn.clicked.connect(self.view.close)

    def show(self):
        """Show the view."""
        logger.debug("Showing the Warning UI.")
        self.view.show()

    def onItemClicked(self, index):
        """Handle the event when the current item in the list widget changes.

        Args:
            index (QModelIndex): The index of the current item.
        """
        if not index.isValid():
            return

        message = self.model.getMessage(index)
        if message:
            self.view.warning_status.setText(message)
        else:
            self.view.warning_status.setText("")

    def onItemDoubleClicked(self, index):
        """Handle the event when an item in the list widget is double-clicked.

        Args:
            index (QModelIndex): The index of the item that was double-clicked.
        """
        if not index.isValid():
            return

        node = self.model.warnings[index.row()]["source"]
        if node:
            utils.navigateToNode(node)
