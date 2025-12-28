from preflight.ui import ui_constants
from preflight.ui.qt import QtWidgets
from preflight.ui.qt import QtCore
from preflight.ui.qt import QtGui


class PreflightWarningGUI(QtWidgets.QDialog):

    def __init__(self, parent=None):
        super().__init__(parent=parent)
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("GridMarkets Preflight - Warnings")

        # Resize the window to it's initial size
        self.resize(ui_constants.INITIAL_WINDOW_WIDTH, ui_constants.INITIAL_WINDOW_HEIGHT)

        # Set minimum dimensions
        self.setMinimumWidth(ui_constants.MINIMUM_WINDOW_WIDTH)
        self.setMinimumHeight(ui_constants.MINIMUM_WINDOW_HEIGHT)

        # Create Widgets
        self.content_widget = QtWidgets.QWidget()
        self.list_view = QtWidgets.QListView()
        self.list_view.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self.warning_status_frame = QtWidgets.QFrame()
        self.warning_status_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.warning_status = QtWidgets.QTextEdit("")
        self.warning_status.setReadOnly(True)
        self.scroll_area = QtWidgets.QScrollArea()
        self.close_btn = QtWidgets.QPushButton("Close")

        # Create Layouts
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.addWidget(self.scroll_area)
        self.layout.addWidget(self.close_btn)

        self.warning_status_frame_layout = QtWidgets.QVBoxLayout(self.warning_status_frame)
        self.warning_status_frame_layout.setContentsMargins(0, 0, 0, 0)
        self.warning_status_frame_layout.addWidget(self.warning_status)

        self.content_layout = QtWidgets.QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.addWidget(self.list_view)
        self.content_layout.addWidget(self.warning_status_frame)

        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(self.content_widget)


class WarningColorDelegate(QtWidgets.QStyledItemDelegate):
    def paint(self, painter, option, index):
        level = index.data(QtCore.Qt.ItemDataRole.UserRole)
        if level == 0:
            color = ui_constants.COLOR_FAIL[0].color()
        elif level == 1:
            color = ui_constants.COLOR_WARN[0].color()
        else:
            color = ui_constants.COLOR_NORM[0].color()
        painter.save()
        pen = QtGui.QPen(color)
        painter.setPen(pen)
        painter.drawText(
            option.rect,
            QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.TextFlag.TextSingleLine,
            index.data(QtCore.Qt.ItemDataRole.DisplayRole)
        )
        painter.restore()
