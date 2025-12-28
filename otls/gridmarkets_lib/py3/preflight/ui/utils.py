import contextlib
from pathlib import Path

import hou

from preflight import utils

from preflight.ui.qt import QtCore
from preflight.ui.qt import QtUiTools
from preflight.ui.qt import QtWidgets
from preflight.ui.qt import QtGui
from preflight.ui.views.message import MessageUI


class UiLoader(QtUiTools.QUiLoader):
    """Overload the default QUiLoader's createWidget method to help with parenting new windows properly."""

    def __init__(self, base_instance):
        """Initialize the UiLoader with a base instance.

        Args:
            base_instance (QObject): The base instance to be used for widget creation.
        """
        QtUiTools.QUiLoader.__init__(self, base_instance)
        self.base_instance = base_instance

    def createWidget(self, class_name, parent=None, name=""):
        """Create a widget with the specified class name, parent, and name.

        This method overrides the default QUiLoader's createWidget method to handle
        the creation of widgets, ensuring proper parenting and attribute setting.

        Args:
            class_name (str): The class name of the widget to be created.
            parent (QWidget, optional): The parent widget. Defaults to None.
            name (str, optional): The name of the widget. Defaults to an empty string.

        Returns:
            QWidget: The created widget instance.
        """
        if parent is None and self.base_instance:
            return self.base_instance
        else:
            widget = QtUiTools.QUiLoader.createWidget(self, class_name, parent, name)
            if self.base_instance:
                setattr(self.base_instance, name, widget)
            return widget


def getUIResource(resource):
    """Retrieve the file path of a UI resource.

    Args:
        resource (str): The name of the resource file to retrieve.

    Returns:
        str: The file path of the resource.

    Raises:
        ValueError: If the resource file does not exist.
    """
    current_dir = Path(__file__).resolve().parent
    resource_file = current_dir / "resources" / resource

    if not resource_file.exists():
        raise ValueError(f"Error retrieving image: [{resource_file.as_posix()}]")

    return resource_file.as_posix()


def loadUi(ui_file, base_instance=None):
    """
    Load a .ui file into the given base_instance (either a QDialog or QMainWindow)
    """
    ui_file_path = getUIResource(f"{ui_file}.ui")
    loader = UiLoader(base_instance)
    uif = QtCore.QFile(ui_file_path)
    uif.open(QtCore.QFile.ReadOnly)
    result = loader.load(uif)
    uif.close()

    return result


def setCSS(base_instance, css=None):
    """
    Load a CSS file to define the style of the window.  By default, will show the window after defining the CSS.
    """

    if not css:
        if not hou.isUIAvailable():
            return

        def amendCSS(css_amendments, selector, properties, tag=None):
            css_selector = css_amendments.setdefault(selector,{})
            css_properties = css_selector.setdefault(tag,[])

            if isinstance(properties, str):
                css_properties.append(properties)
            else:
                for property in properties:
                    css_properties.append(property)

        images = {
            "image_tree_branch_line": None,
            "image_tree_branch_end": None,
            "image_tree_branch_more": None,
            "image_tree_plus": None,
            "image_tree_minus": None,

            "image_checkbox_unchecked": None,
            "image_checkbox_checked": None,
            "image_checkbox_indeterminate": None,

            "image_checkbox_unchecked_hover": None,
            "image_checkbox_checked_hover": None,
            "image_checkbox_indeterminate_hover": None,

            "image_icon_empty": None,
            "image_icon_extra_file": None,
            "image_icon_scanned_file": None,
            "image_icon_backtick": None,
            "image_icon_scan_folder": None,
            "image_icon_scanned_folder": None,
            "image_icon_disabled_folder": None,
            "image_icon_disabled_extra_folder": None,
            "image_icon_disabled_scan_folder": None,
            "image_icon_disabled_scanned_folder": None,
            "image_icon_error_folder": None,
            "image_icon_error_extra_folder": None,
            "image_icon_error_scan_folder": None,
            "image_icon_error_scanned_folder": None,
        }

        for image_name in images.keys():
            image_file = getUIResource(f"{image_name}.png")
            images[image_name] = image_file

        css_amendments = {}
        amendCSS(css_amendments, "*", ["font-size: 14pt",   "font-weight: bold"], tag="maintitle")
        amendCSS(css_amendments, "*", ["font-size: 10pt",   "font-weight: bold"], tag="subtitle")
        amendCSS(css_amendments, "*", ["font-size: 10pt",   "font-weight: bold",  "color:  #777"], tag="subtitle_gray")
        amendCSS(css_amendments, "*", ["font-size: 7.5pt",  "color:  #777"],      tag="description")
        amendCSS(css_amendments, "*", ["font-size: 7.5pt",  "color:  #AA7"],      tag="note")
        amendCSS(css_amendments, "*", ["font-size: 8.5pt",  "color:  #AA7",
                                       "font-family:Consolas,Monaco,Lucida Console,Liberation Mono,DejaVu Sans Mono,Bitstream Vera Sans Mono,Courier New, monospace;",
                                       ],      tag="note_mono")
        amendCSS(css_amendments, "*", ["font-size: 8.5pt",  "color:  #AA7"],      tag="bignote")
        amendCSS(css_amendments, "*", ["font-size: 7.5pt",  "color:  #A77"],      tag="warning")
        amendCSS(css_amendments, "*", ["font-size: 8.5pt",  "color:  #AA7","font: courier",       "font-weight: bold"],      tag="bignotebold")
        amendCSS(css_amendments, "*", ["font-size: 9pt",    "color:  #A77",       "font-weight: bold"],      tag="bigwarning")

        amendCSS(css_amendments, "*", ["color:  #AAA", "background: rgb(45, 45, 45)"],     tag="status_info")
        amendCSS(css_amendments, "*", ["color:  #FF0", "background: rgb(45, 45, 45)"],     tag="status_warn")
        amendCSS(css_amendments, "*", ["color:  #AAA", "background: rgb(45, 45, 45)"],     tag="status_disable")
        # amendCSS(css_amendments, "*", ["color:  #0FF"],     tag="status_special")
        amendCSS(css_amendments, "*", ["color:  #0F0", "background: rgb(45, 45, 45)"],     tag="status_special")
        amendCSS(css_amendments, "*", ["color:  #0F0", "background: rgb(45, 45, 45)"],     tag="status_success")
        amendCSS(css_amendments, "*", ["color:  #F00", "background: rgb(45, 45, 45)",      "font-weight: bold"],     tag="status_error")

        amendCSS(css_amendments, "*", ["color:  #AAA"],     tag="display_info")
        amendCSS(css_amendments, "*", ["color:  #FF0"],     tag="display_warn")
        amendCSS(css_amendments, "*", ["color:  #AAA"],     tag="display_disable")
        amendCSS(css_amendments, "*", ["color:  #0FF"],     tag="display_special")
        # amendCSS(css_amendments, "*", ["color:  #0F0"],     tag="display_special")
        amendCSS(css_amendments, "*", ["color:  #0F0"],     tag="display_success")
        amendCSS(css_amendments, "*", ["color:  #F00",      "font-weight: bold"],     tag="display_error")
        amendCSS(css_amendments, "*", ["color:  #F00",      "font-weight: bold",
                                       "font-family:Consolas,Monaco,Lucida Console,Liberation Mono,DejaVu Sans Mono,Bitstream Vera Sans Mono,Courier New, monospace;",
                                       ],     tag="display_error_mono")

        amendCSS(css_amendments,
                 "QTreeView::branch:has-siblings:!adjoins-item",
                 "border-image: url(%s) 0" % images["image_tree_branch_line"]
                 )

        amendCSS(css_amendments,
                 "QTreeView::branch:has-siblings:adjoins-item",
                 "border-image: url(%s) 0" % images["image_tree_branch_more"]
                 )

        amendCSS(css_amendments,
                 "QTreeView::branch:!has-children:!has-siblings:adjoins-item",
                 "border-image: url(%s) 0" % images["image_tree_branch_end"]
                 )

        amendCSS(css_amendments,
                 "QTreeView::branch:closed:has-children:has-siblings",
                 [
                     "image: url(%s)" % images["image_tree_plus"],
                     "border-image: url(%s) 0" % images["image_tree_branch_more"]
                 ]
                 )

        amendCSS(css_amendments,
                 "QTreeView::branch:closed:has-children:!has-siblings",
                 [
                     "image: url(%s)" % images["image_tree_plus"],
                     "border-image: url(%s) 0" % images["image_tree_branch_end"]
                 ]
                 )

        amendCSS(css_amendments,
                 "QTreeView::branch:open:has-children:has-siblings",
                 [
                     "image: url(%s)" % images["image_tree_minus"],
                     "border-image: url(%s) 0" % images["image_tree_branch_more"]
                 ]
                 )

        amendCSS(css_amendments,
                 "QTreeView::branch:open:has-children:!has-siblings",
                 [
                     "image: url(%s)" % images["image_tree_minus"],
                     "border-image: url(%s) 0" % images["image_tree_branch_end"]
                 ]
                 )

        amendCSS(css_amendments,
                 "QCheckBox::indicator:unchecked,QTreeView::indicator:unchecked,QTableView::indicator:unchecked,QListView::indicator:unchecked",
                 "image: url(%s) 0" % images["image_checkbox_unchecked"]
                 )

        amendCSS(css_amendments,
                 "QCheckBox::indicator:checked,QTreeView::indicator:checked,QTableView::indicator:checked,QListView::indicator:checked",
                 "image: url(%s) 0" % images["image_checkbox_checked"]
                 )

        amendCSS(css_amendments,
                 "QCheckBox::indicator:indeterminate,QTreeView::indicator:indeterminate,QTableView::indicator:indeterminate,QListView::indicator:indeterminate",
                 "image: url(%s) 0" % images["image_checkbox_indeterminate"]
                 )

        amendCSS(css_amendments,
                 "QCheckBox::indicator:unchecked:hover,QTreeView::indicator:unchecked:hover,QTableView::indicator:unchecked:hover,QListView::indicator:unchecked:hover",
                 "image: url(%s) 0" % images["image_checkbox_unchecked_hover"]
                 )

        amendCSS(css_amendments,
                 "QCheckBox::indicator:checked:hover,QTreeView::indicator:checked:hover,QTableView::indicator:checked:hover,QListView::indicator:checked:hover",
                 "image: url(%s) 0" % images["image_checkbox_checked_hover"]
                 )

        amendCSS(css_amendments,
                 "QCheckBox::indicator:indeterminate:hover,QTreeView::indicator:indeterminate:hover,QTableView::indicator:indeterminate:hover,QListView::indicator:indeterminate:hover",
                 "image: url(%s) 0" % images["image_checkbox_indeterminate_hover"]
                 )

        amendCSS(css_amendments, "QTableView", "border: none")
        amendCSS(css_amendments, "QTableView::item", "border: none")

        amendCSS(css_amendments,
                 "QToolButton",
                 [
                     "border-radius: 4px",
                     "padding-top: 0px",
                     "padding-bottom: 0px",
                     "padding-right: 0px",
                     "padding-left: 0px",
                     "margin: 0px",
                  ],
                 tag="short"
                 )

        # {
        #     border: 1
        #     px solid rgb(25, 25, 25);
        #     border-right: 0;
        #     padding: 4px;
        #     background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
        #                 stop: 0.0 rgb(58, 58, 58),
        #                 stop: 1.0 rgb(38, 38, 38) );
        # }

        amendCSS(css_amendments,
                 "*",
                 [
                     "background: rgb(45, 45, 45)",
                  ],
                 tag="dark_bg"
                 )

        # amendCSS(css_amendments,
        #          "QProgressBar",
        #          [
        #              "background-color: rgb(145, 145, 145)",
        #              "color: black",
        #              "font-size: 10pt",
        #              "font-weight: bold"
        #          ]
        #          )


        # amendCSS(css_amendments,
        #          "QProgressBar::chunk",
        #          ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(185, 134, 32), stop:1 rgb(255, 230, 127))",
        #           "color: black"],
        #          tag="bar_yellow"
        #          )
        #
        # amendCSS(css_amendments,
        #          "QProgressBar::chunk",
        #          ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(185, 34, 32), stop:1 rgb(255, 130, 127))",
        #           "color: black"],
        #          tag="bar_red"
        #          )


        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(64, 58, 32), stop:1 rgb(128, 115, 64))",
                  "color: black"],
                 tag="bar_yellow"
                 )

        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(64, 64, 64), stop:1 rgb(128, 128, 128))",
                  "color: black"],
                 tag="bar_gray"
                 )

        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(64, 0, 64), stop:1 rgb(128, 0, 128))",
                  "color: black"],
                 tag="bar_purple"
                 )

        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(0, 0, 64), stop:1 rgb(0, 0, 128))",
                  "color: black"],
                 tag="bar_blue"
                 )

        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(0, 64, 0), stop:1 rgb(0, 128, 0))",
                  "color: black"],
                 tag="bar_green"
                 )

        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(0, 64, 64), stop:1 rgb(0, 128, 128))",
                  "color: black"],
                 tag="bar_cyan"
                 )

        amendCSS(css_amendments,
                 "QProgressBar::chunk",
                 ["background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgb(64, 0, 0), stop:1 rgb(128, 0, 0))",
                  "color: black"],
                 tag="bar_red"
                 )

        stylesheet = hou.qt.styleSheet()
        stylesheet = stylesheet.replace('QTreeView::item\n',            'DummyWidget\n')
        stylesheet = stylesheet.replace('QCheckBox\n',                  'DummyWidget\n')
        # stylesheet = stylesheet.replace('QTableview\n',                  'DummyWidget\n')
        stylesheet = stylesheet.replace('QCheckBox:disabled\n',         'DummyWidget\n')
        stylesheet = stylesheet.replace('QLabel:enabled\n',             'DummyWidget\n')

        for css_selector in sorted(css_amendments.keys(),key=utils.natural_sort_key):
            css = css_amendments[css_selector]
            for css_tag, css_properties in css.items():
                block = [""]

                if css_tag:
                    block.append('%s[%s="true"]' % (css_selector,css_tag))
                else:
                    block.append('%s' % (css_selector))
                block.append('{')
                for css_property in css_properties:
                    block.append("    %s;" % css_property)
                block.append('}')

                stylesheet += "\n".join(block)

        css = stylesheet
        base_instance.css_images = images

    base_instance.setStyleSheet(css)


def setProperty(control, _property):
    with contextlib.suppress(IndexError):
        for dynamic_property in control.dynamicPropertyNames():
            remove_property = str(dynamic_property)
            if not remove_property.startswith("_"):
                control.setProperty(remove_property,None)

    control.setProperty(_property,True)
    control.style().unpolish(control)
    control.style().polish(control)
    control.update()


def center(base_instance):
    """
    Center the GUI in the screen, so that it doesn't show up in the top left or off-screen when the window is launched.
    """
    geo = base_instance.geometry()

    screen = QtWidgets.QApplication.screenAt(QtGui.QCursor().pos())
    if not screen:
        return

    centerPoint = screen.availableGeometry().center()
    geo.moveCenter(centerPoint)
    base_instance.setGeometry(geo)


def displayMessage(message, title="GridMarkets Error", severity=None, details=None, qt=False):
    """Display a message dialog box.

    Args:
        message (str): The message to be displayed in the dialog.
        title (str, optional): The title of the dialog window. Defaults to "GridMarkets Error".
        severity (hou.severityType, optional): The severity level of the message. Defaults to None.
        details (str, optional): Additional details to be displayed in the dialog. Defaults to None.
        qt (bool, optional): If True, use a Qt-based dialog. If False, use a Houdini UI dialog. Defaults to False.

    Returns:
        MessageUI or None: Returns a MessageUI instance if `qt` is True, otherwise None.
    """
    if not severity:
        severity = hou.severityType.Error
    try:
        if qt:
            return MessageUI(str(message), title)
        else:
            if not details:
                details = ""
            return hou.ui.displayMessage(str(message), severity=severity, title=title, details=str(details))
    except Exception:
        print(title, str(message))
