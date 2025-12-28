import hou

from preflight.ui import utils as ui_utils
from preflight.ui.qt import QtCore
from preflight.ui.qt import QtWidgets


class MessageUI(QtWidgets.QDialog):

    def __init__(self, message, title="GridMarkets Error"):
        parent = hou.qt.mainWindow() if hou.isUIAvailable() else None
        super().__init__(parent, QtCore.Qt.WindowType.WindowStaysOnTopHint)

        self.ui = ui_utils.loadUi("ui_gridmarkets_message", self)
        self.ui.but_okay.clicked.connect(self.close)
        self.ui.label_maintitle.setText(title)
        self.ui.label_info.setText(message)
        self.adjustSize()

        ui_utils.center(self)
        ui_utils.setCSS(self)
        self.exec()
