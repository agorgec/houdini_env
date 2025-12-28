from preflight.ui.qt import QtCore
from preflight.ui.views import delegates


class JobTreeController(QtCore.QObject):
    """Controller for managing the job tree view.

    Attributes:
        view (QTreeView): The job tree view.
        model (QAbstractItemModel): The model representing the job tree data.
    """
    item_clicked = QtCore.Signal(object)

    def __init__(self, view, model):
        """Initialize the JobTreeController.

        This constructor sets up the local and remote file tree views, assigns the model,
        and calls methods to set up the views and connect signals.

        Args:
            view (QTreeView): The local file tree view.
            model (QAbstractItemModel): The model representing the file tree data.
        """
        super().__init__()
        self.view = view
        self.model = model
        self.setupView()
        self.connectSignals()

    def setupView(self):
        """Set up the view for the job tree."""
        self.view.setModel(self.model)
        self.view.show()

    def connectSignals(self):
        """Connect signals to their respective slots."""
        self.view.clicked.connect(self.clickJob)

    def clickJob(self, index=None):
        """Handle the job click event in the tree.

        This method emits the item_clicked signal.

        Args:
            index (QModelIndex, optional): The index of the clicked file. Defaults to None.
        """
        self.item_clicked.emit(index)


class JobDetailsController(QtCore.QObject):
    """Controller for managing the job details view.

    This class handles the setup and configuration of the job details view,
    including setting the model and configuring the header alignment.

    Attributes:
        view (QTableView): The view for displaying job details.
        model (QAbstractItemModel): The model representing the job details data.
    """

    def __init__(self, view, model):
        """
        Initialize the JobDetailsController.

        This constructor sets up the job details view and assigns the model.

        Args:
            view (QTableView): The view for displaying job details.
            model (QAbstractItemModel): The model representing the job details data.
        """
        super().__init__()
        self.view = view
        self.model = model
        self.setupView()
        self.connectSignals()

    def setupView(self):
        """Set up the view for the job tree."""
        self.view.setModel(self.model)
        self.view.setItemDelegateForColumn(0, delegates.BoldDelegate(self))
        self.view.setItemDelegateForColumn(1, delegates.EditableDelegate(self, self.model))

    def connectSignals(self):
        """Connect signals to their respective slots."""
        self.view.clicked.connect(self.clickJobDetails)

    def clickJobDetails(self, index):
        """Handle the job details click event in the table view.

        This method updates the current index, clears the selection, and selects the clicked item.

        Args:
            index (QModelIndex): The index of the clicked item.
        """
        if not index: index = self.view.currentIndex()

        selection_model = self.view.selectionModel()
        selection_model.clearSelection()

        if index.isValid():
            self.view.currentIndex = index
            selection_model.select(index, QtCore.QItemSelectionModel.SelectionFlag.Select)
