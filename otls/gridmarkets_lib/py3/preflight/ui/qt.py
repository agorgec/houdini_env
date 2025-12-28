import importlib

QtCore = None
QtGui = None
QtWidgets = None
QtUiTools = None

binding = None
qt_major_version = None
qt_version = None
qt_version_info = None

# Favor PySide6
_BINDINGS = ["PySide6", "PySide2", "PyQt6", "PyQt5"]

for mod in _BINDINGS:
    try:
        QtCore = importlib.import_module(f"{mod}.QtCore")
        QtGui = importlib.import_module(f"{mod}.QtGui")
        try:
            QtWidgets = importlib.import_module(f"{mod}.QtWidgets")
        except ImportError:
            QtWidgets = QtGui
        try:
            QtUiTools = importlib.import_module(f"{mod}.QtUiTools")
        except ImportError:
            QtUiTools = None

        binding = mod
        if hasattr(QtCore, "__version__"):  # PySide
            qt_version = QtCore.__version__
        elif hasattr(QtCore, "QT_VERSION_STR"):  # PyQt
            qt_version = QtCore.QT_VERSION_STR
        else:
            qt_version = "0.0.0"
        qt_version_info = tuple(map(int, qt_version.split(".")))
        qt_major_version = qt_version_info[0]
        break
    except ImportError:
        continue

if binding is None:
    raise ImportError("No compatible Qt binding found (PySide2/6 or PyQt5/6).")

# Backwards compatibility
if qt_major_version == 5:
    class _AlignmentFlag:
        AlignLeft = QtCore.Qt.AlignLeft
        AlignRight = QtCore.Qt.AlignRight
        AlignHCenter = QtCore.Qt.AlignHCenter
        AlignTop = QtCore.Qt.AlignTop
        AlignBottom = QtCore.Qt.AlignBottom
        AlignVCenter = QtCore.Qt.AlignVCenter
        AlignCenter = QtCore.Qt.AlignCenter
    QtCore.Qt.AlignmentFlag = _AlignmentFlag

    class _WindowType:
        Window = QtCore.Qt.Window
        Dialog = QtCore.Qt.Dialog
        Popup = QtCore.Qt.Popup
        Tool = QtCore.Qt.Tool
        WindowStaysOnTopHint = QtCore.Qt.WindowStaysOnTopHint
    QtCore.Qt.WindowType = _WindowType

    class _CheckState:
        Unchecked = QtCore.Qt.Unchecked
        PartiallyChecked = QtCore.Qt.PartiallyChecked
        Checked = QtCore.Qt.Checked
    QtCore.Qt.CheckState = _CheckState

    class _ItemFlag:
        NoItemFlags = QtCore.Qt.NoItemFlags
        ItemIsEnabled = QtCore.Qt.ItemIsEnabled
        ItemIsSelectable = QtCore.Qt.ItemIsSelectable
        ItemIsEditable = QtCore.Qt.ItemIsEditable
        ItemIsUserCheckable = QtCore.Qt.ItemIsUserCheckable
        ItemIsDragEnabled = QtCore.Qt.ItemIsDragEnabled
        ItemIsDropEnabled = QtCore.Qt.ItemIsDropEnabled
    QtCore.Qt.ItemFlag = _ItemFlag

    class _ItemDataRole:
        DisplayRole = QtCore.Qt.DisplayRole
        DecorationRole = QtCore.Qt.DecorationRole
        EditRole = QtCore.Qt.EditRole
        ToolTipRole = QtCore.Qt.ToolTipRole
        ForegroundRole = QtCore.Qt.ForegroundRole
        BackgroundRole = QtCore.Qt.BackgroundRole
        CheckStateRole = QtCore.Qt.CheckStateRole
        UserRole = QtCore.Qt.UserRole
        FontRole = QtCore.Qt.FontRole
        SizeHintRole = QtCore.Qt.SizeHintRole

    QtCore.Qt.ItemDataRole = _ItemDataRole

    class _TextFlag:
        TextSingleLine = QtCore.Qt.TextSingleLine
        TextWordWrap = QtCore.Qt.TextWordWrap
    QtCore.Qt.TextFlag = _TextFlag

    class _SelectionFlag:
        Select = QtCore.QItemSelectionModel.Select
        Deselect = QtCore.QItemSelectionModel.Deselect
        Toggle = QtCore.QItemSelectionModel.Toggle
        Clear = QtCore.QItemSelectionModel.Clear
        SelectCurrent = QtCore.QItemSelectionModel.SelectCurrent
        ToggleCurrent = QtCore.QItemSelectionModel.ToggleCurrent
        ClearAndSelect = QtCore.QItemSelectionModel.ClearAndSelect
        Rows = QtCore.QItemSelectionModel.Rows
        Columns = QtCore.QItemSelectionModel.Columns
    QtCore.QItemSelectionModel.SelectionFlag = _SelectionFlag

    class _BrushStyle:
        NoBrush = QtCore.Qt.NoBrush
        SolidPattern = QtCore.Qt.SolidPattern
        Dense1Pattern = QtCore.Qt.Dense1Pattern
        Dense2Pattern = QtCore.Qt.Dense2Pattern
        Dense3Pattern = QtCore.Qt.Dense3Pattern
        Dense4Pattern = QtCore.Qt.Dense4Pattern
        Dense5Pattern = QtCore.Qt.Dense5Pattern
        Dense6Pattern = QtCore.Qt.Dense6Pattern
        Dense7Pattern = QtCore.Qt.Dense7Pattern
        HorPattern = QtCore.Qt.HorPattern
        VerPattern = QtCore.Qt.VerPattern
        CrossPattern = QtCore.Qt.CrossPattern
        BDiagPattern = QtCore.Qt.BDiagPattern
        FDiagPattern = QtCore.Qt.FDiagPattern
        DiagCrossPattern = QtCore.Qt.DiagCrossPattern
    QtCore.Qt.BrushStyle = _BrushStyle

    if not hasattr(QtWidgets.QDialog, "exec"):
        QtWidgets.QDialog.exec = QtWidgets.QDialog.exec_

    def _screenAt(pos):
        desktop = QtWidgets.QApplication.desktop()
        screen_number = desktop.screenNumber(pos)
        return desktop.screenGeometry(screen_number)
    if not hasattr(QtWidgets.QApplication, "screenAt"):
        QtWidgets.QApplication.screenAt = staticmethod(_screenAt)
