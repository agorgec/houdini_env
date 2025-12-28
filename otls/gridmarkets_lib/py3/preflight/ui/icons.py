"""Library module for managing a dictionary of Houdini icons for use in QT Applications."""
from pathlib import Path

import hou

from preflight.ui import utils as ui_utils
from preflight.ui.qt import QtGui

ICON_SIZE = 32  # Should be 16, but houdini doesn't extract icons that small reliably
ICONS = dict()


def getIcon(icon_path, size=ICON_SIZE):
    """Retrieve or create a QtGui.QIcon based on the given icon path and size.

    Args:
        icon_path (str): The path or identifier for the icon.
        size (int): The size of the icon. Defaults to ICON_SIZE.

    Returns:
        QtGui.QIcon: The icon corresponding to the specified path and size.
    """
    icons_for_size = ICONS.setdefault(size,{})

    # Add the icon path to the dictionary if not already added
    if icon_path not in icons_for_size:
        if Path(icon_path).exists():
            # If this is a real path, make an icon out of the file on disk
            qt_icon = QtGui.QIcon(icon_path)
        else:
            # Not a real path, so probably a houdini built-in icon
            if hou.isUIAvailable():
                qt_icon = hou.qt.Icon(icon_path, size, size)
            # If no UI, then just use a generic icon
            else:
                qt_icon = QtGui.QIcon(ui_utils.getUIResource("image_icon_empty.png"))

        icons_for_size[icon_path] = qt_icon
        ICONS[size][icon_path] = qt_icon

    # Return the cached icon file
    return icons_for_size[icon_path]


def getNodeIcon(node, size=ICON_SIZE):
    """Return a QtGui.QIcon for a specific Houdini node.

    Args:
        node (hou.Node): The Houdini node to get the icon for.
        size (int): The size of the icon. Defaults to ICON_SIZE.

    Returns:
        QtGui.QIcon: The icon corresponding to the specified Houdini node and size.
    """
    node_definition = node.type().definition()
    icon_path = node_definition.icon()
    return getIcon(icon_path, size)


def getParmIcon(parm, size=ICON_SIZE):
    """Return a QtGui.QIcon for a specific parameter data type.

    Args:
        parm (hou.Parm or hou.ParmTuple): The parameter or parameter type to get the icon for.
        size (int): The size of the icon. Defaults to ICON_SIZE.

    Returns:
        QtGui.QIcon: The icon corresponding to the specified parameter data type and size.
    """
    typedict = {
        "string":"string",
        "menu":"ordinal_menu",
        "button":"button",
        "ramp":"ramp",
        "label":"label",
        "toggle":"boolean",
        "folder":"folder",
        "int":{
            "regular": {
                1:"int",
                2:"int_vector2",
                3:"int_vector",
                4:"int_vector4"
            },
            "logarithmic":"int_log"
        },
        "float":{
            "regular":{
                1:"float",
                2:"vector2",
                3:"vector",
                4:"vector4",
                },
            "logarithmic":"float_log",
            "colorsquare":{
                1:"float",
                3:"rgb",
                4:"rgba"
            },
            "angle":"angle",
            "vector":"direction_vector"
        }
    }

    if not parm:
        # If not a parm, then it is a folder
        icon_path = "DATATYPES_folder"

    elif parm == "ramp":
        icon_path = "DATATYPES_ramp"

    else:
        parm_type = parm.parmTemplate().type().name().lower()
        parm_look = parm.parmTemplate().look().name().lower()
        parm_count = parm.parmTemplate().numComponents() if isinstance(parm,hou.ParmTuple) else 1

        icon_name = typedict[parm_type]
        if not isinstance(icon_name, str):
            icon_name = icon_name.get(parm_look,"regular")

        if not isinstance(icon_name, str):
            icon_name = icon_name.get(parm_count,1)

        icon_path = f"DATATYPES_{icon_name}"

    return getIcon(icon_path, size)


def getLanguageIcon(type_name="Literal", size=ICON_SIZE):
    """Return a QtGui.QIcon for a specific parameter data type.

    Args:
        type_name (str): The type of the parameter (e.g., 'Literal', 'HScript', 'Python'). Defaults to 'Literal'.
        size (int): The size of the icon. Defaults to ICON_SIZE.

    Returns:
        QtGui.QIcon: The icon corresponding to the specified parameter data type and size.
    """
    language_icons = {
        "literal": "BUTTONS_calc",
        "hscript": "BUTTONS_hscript",
        "python": "MISC_python",
        "dso": "MISC_generic",
        "keyframed": "BUTTONS_scope",
        "backticked": ui_utils.getUIResource("image_icon_backtick.png"),
        "not_mutual": "MISC_faq",
        "copied": "SOP_attribcopy",
        "referenced": "BUTTONS_link",
        "empty": ui_utils.getUIResource("image_icon_empty.png"),
    }
    icon_path = language_icons.get(type_name.lower(), "MISC_generic")
    return getIcon(icon_path, size)


def getFileIcon(type_name="Directory", size=ICON_SIZE, is_seq=False):
    """Return a QtGui.QIcon for a specific file type.

    Args:
        type_name (str): The type of the file (e.g., 'Directory', 'file', 'jpg'). Defaults to 'Directory'.
        size (int): The size of the icon. Defaults to ICON_SIZE.
        is_seq (bool): Whether the file is part of a sequence. Defaults to False.

    Returns:
        QtGui.QIcon: The icon corresponding to the specified file type and size.
    """
    file_icons = {
        "dir": "BUTTONS_folder",
        "directory": "BUTTONS_folder",
        "folder": "BUTTONS_folder",
        "file": "DESKTOP_blank",
        "hda": "DESKTOP_otl",
        "hdalc": "DESKTOP_otl",
        "hdanc": "DESKTOP_otl",
        "otl": "DESKTOP_otl",
        "hip": "DESKTOP_hip",
        "hiplc": "DESKTOP_hip",
        "hipnc": "DESKTOP_hipnc",
        "file_extra": ui_utils.getUIResource("image_icon_extra_file.png"),
        "file_scanned": ui_utils.getUIResource("image_icon_scanned_file.png"),
        "directory_extra": "BUTTONS_import_library",
        "directory_scan": ui_utils.getUIResource("image_icon_scan_folder.png"),
        "directory_scanned": ui_utils.getUIResource("image_icon_scanned_folder.png"),
        "directory_disabled": ui_utils.getUIResource("image_icon_disabled_folder.png"),
        "directory_disabled_extra": ui_utils.getUIResource("image_icon_disabled_extra_folder.png"),
        "directory_disabled_scan": ui_utils.getUIResource("image_icon_disabled_scan_folder.png"),
        "directory_disabled_scanned": ui_utils.getUIResource("image_icon_disabled_scanned_folder.png"),
        "directory_error": ui_utils.getUIResource("image_icon_error_folder.png"),
        "directory_error_extra": ui_utils.getUIResource("image_icon_error_extra_folder.png"),
        "directory_error_scan": ui_utils.getUIResource("image_icon_error_scan_folder.png"),
        "directory_error_scanned": ui_utils.getUIResource("image_icon_error_scanned_folder.png"),
        "rat": "DESKTOP_rat",
        "pic": "DESKTOP_pic",
        "abc": "SOP_alembic",
        "vdb": "COMMON_openvdb",
        "usd": "COMMON_usd",
        "usda": "COMMON_usd",
        "usdc": "COMMON_usd",
        "jpg": "DATATYPES_image_file",
        "jpeg": "DATATYPES_image_file",
        "png": "DATATYPES_image_file",
        "tif": "DATATYPES_image_file",
        "tiff": "DATATYPES_image_file",
        "gif": "DATATYPES_image_file",
        "tga": "DATATYPES_image_file",
        "pxr": "DATATYPES_image_file",
        "image": "DATATYPES_image_file",
        "exr": "DATATYPES_image_file",
        "bgeo": "DESKTOP_geo",
        "sc": "DESKTOP_geo",
        "gz": "DESKTOP_geo",
        "sim": "DESKTOP_geo",
    }
    sequence_icons = {
        "bgeo": "DESKTOP_geo_sequence",
        "sc": "DESKTOP_geo_sequence",
        "gz": "DESKTOP_geo_sequence",
        "sim": "DESKTOP_geo_sequence",
        "exr": "DESKTOP_image_sequence",
        "jpg": "DESKTOP_image_sequence",
        "jpeg": "DESKTOP_image_sequence",
        "png": "DESKTOP_image_sequence",
        "tif": "DESKTOP_image_sequence",
        "tiff": "DESKTOP_image_sequence",
        "gif": "DESKTOP_image_sequence",
        "tga": "DESKTOP_image_sequence",
        "rat": "DESKTOP_image_sequence",
        "pic": "DESKTOP_image_sequence",
    }
    if is_seq:
        icon_path = sequence_icons.get(type_name.lower(), "DESKTOP_blank")
    else:
        icon_path = file_icons.get(type_name.lower(), "DESKTOP_blank")
    return getIcon(icon_path, size)


def getActionIcon(type_name, size=ICON_SIZE):
    """Return a QtGui.QIcon for a specific action type.

    Args:
        type_name (str): The type of the action (e.g., 'upload', 'download', 'info').
        size (int): The size of the icon. Defaults to ICON_SIZE.

    Returns:
        QtGui.QIcon: The icon corresponding to the specified action type and size.
    """
    action_icons = {
        "upload": "BUTTONS_up",
        "keep": "BUTTONS_pinned",
        "download": "BUTTONS_down",
        "info": "BUTTONS_info",
        "warning": "STATUS_warning",
        "error": "STATUS_error",
        "help": "BUTTONS_help",
        "ignore": "BUTTONS_layer_mute",
        "unlocked": ui_utils.getUIResource("image_icon_empty.png"),
        "locked": "NODEFLAGS_hardlock",
    }
    icon_path = action_icons.get(type_name.lower(), ui_utils.getUIResource("image_icon_empty.png"))
    return getIcon(icon_path, size)
