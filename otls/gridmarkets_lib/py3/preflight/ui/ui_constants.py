from preflight.ui.qt import QtCore
from preflight.ui.qt import QtGui


# Preflight GUI
DEFAULT_RENDER_INSTANCES =  0
DEFAULT_MAX_THROUGHPUT = DEFAULT_RENDER_INSTANCES
DEFAULT_CREDITS_BUDGET =    0

COLOR_NORM = (None,None)
COLOR_SUCCESS = (QtGui.QBrush(QtGui.QColor(75,150,75)), QtGui.QBrush(QtGui.QColor(0,255,0)))
COLOR_WARN = (QtGui.QBrush(QtGui.QColor(150,150,75)), QtGui.QBrush(QtGui.QColor(255,255,0)))
COLOR_FAIL = (QtGui.QBrush(QtGui.QColor(150,75,75)), QtGui.QBrush(QtGui.QColor(255,0,0)))
COLOR_DISABLE = (QtGui.QBrush(QtGui.QColor(100,100,100)), QtGui.QBrush(QtGui.QColor(200,200,200)))
COLOR_HDA = (COLOR_SUCCESS[0], COLOR_SUCCESS[1])
COLOR_EXTRA = (COLOR_SUCCESS[0], COLOR_SUCCESS[1])
ICON_SIZE = QtCore.QSize(16, 16)

FILE_HEADER_LOCAL = "Path"
FILE_HEADER_SIZE = "Size"
FILE_HEADER_UPLOAD = "Upload"
FILE_HEADER_DOWNLOAD = "Download"
FILE_HEADER_IGNORE = "Ignore"
SCAN_HEADER_LABEL = "Scan Defaults"

FILE_HEADERS = [FILE_HEADER_LOCAL,
                FILE_HEADER_SIZE,
                FILE_HEADER_UPLOAD,
                FILE_HEADER_DOWNLOAD]

FILE_HEADER_DESCRIPTION = {FILE_HEADER_LOCAL: "The directory tree for all local project files.",
                           FILE_HEADER_SIZE: "File size.",
                           FILE_HEADER_UPLOAD: "Upload:\nFiles you need to upload\nfor the scene to render correctly.",
                           FILE_HEADER_DOWNLOAD: "Download:\nFiles you want to be\navailable for downloading after\nyour job completes.",
                           FILE_HEADER_IGNORE: "Ignore:\nFile paths included in the\nscene file, but should be ignored\nby the preflight process.",
                           SCAN_HEADER_LABEL: "Scanned directories can set defaults for\nupload, download, and long term storage\nfor any files scanned."}

DOWNLOAD_FRAMES_PLACEHOLDER_TEXT = "All Stored Frames"
DEFAULT_MACHINES_TEXT = "Default machine (based on your portal settings)"

STATUS_INFO = 0
STATUS_WARN = 1
STATUS_ERROR = 2
STATUS_DISABLE = 3
STATUS_SPECIAL = 4

LIST_STRING_SEPARATOR = ", "

HELP_URL = "https://support.gridmarkets.com/portal/en/kb/gridmarkets-knowledge-base/houdini"

# Warning GUI
NODE_WARNING_TIMESHIFT = 1 << 0
NODE_WARNING_DSOS = 1 << 1
PARM_WARNING_HSCRIPT_N = 1 << 2
PARM_WARNING_HSCRIPT_NRENDER = 1 << 3
PARM_WARNING_BACK_TICKS = 1 << 4
PARM_WARNING_ABSOLUTE_PATH = 1 << 5
PARM_WARNING_TEMP_OUTPUT = 1 << 6

INITIAL_WINDOW_WIDTH = 500
INITIAL_WINDOW_HEIGHT = 650
MINIMUM_WINDOW_WIDTH = 200
MINIMUM_WINDOW_HEIGHT = 200

BYPASS_COLOR = QtGui.QBrush(QtGui.QColor(140, 140, 140))