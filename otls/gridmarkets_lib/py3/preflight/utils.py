import contextlib
import hashlib
import itertools
import json
import logging
import os
import re
from pathlib import Path

import hou
import toolutils

import constants
from gridmarkets import EnvoyClient
from gridmarkets import errors
from preflight.ui import ui_constants
from utility import environment


def setup_logger():
    _logger = logging.getLogger("my_project")
    log_level = os.getenv("GM_PREFLIGHT_LOG_LEVEL", "INFO").upper()
    _logger.setLevel(log_level)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)

    formatter = logging.Formatter("%(asctime)s: %(levelname)s - %(module)s.%(funcName)s: %(message)s")
    console_handler.setFormatter(formatter)

    if not _logger.hasHandlers():
        _logger.addHandler(console_handler)

    return _logger


logger = setup_logger()


def normalizePath(path_str):
    """Normalize a file path to a consistent format.

    This function converts a file path string to a Path object and ensures that
    the drive letter is capitalized if it's a Windows-style path.

    Args:
        path_str (str): The file path string to normalize.
    """
    path = Path(path_str)
    # Only Window path's have a drive
    if path.drive:
        drive = path.drive.upper()
        rest = path.relative_to(path.anchor)
        return Path(f"{drive}/") / rest
    return path


def navigateToNode(node):
    """Navigate to a node in the network editor.

    This function sets the current node in the network editor to the specified node
    and homes the network editor to the selection.

    Args:
        node (hou.Node): The node to navigate to.
    """
    pane_tab = hou.ui.paneTabOfType(hou.paneTabType.NetworkEditor)
    if not pane_tab:
        return
    pane_tab.setCurrentNode(node)
    toolutils.homeToSelectionNetworkEditorsFor(node)


def retrieveMachineTypes(category=EnvoyClient.MACHINE_CATEGORY_ALL, filter_by_is_simulation=False, is_simulation=False, plugin=None):
    """Retrieve a list of available GridMarkets machine types.

    Args:
        category (str): The category of machine types to retrieve. Defaults to EnvoyClient.MACHINE_CATEGORY_ALL.
        filter_by_is_simulation (bool): Whether to filter the machine types by simulation status. Defaults to False.
        is_simulation (bool): Whether the machine types are for simulation jobs. This is ignored if
            filter_by_is_simulation is False. Defaults to False.
        plugin: The plugin to gather machines for.  Will default to Karma since it has CPU and GPU machines in its list if a plugin
            not provided or not present in the list of plugins. 

    Returns:
        list: A list of dicts with the machine types info.
    """
    if not plugin:
        plugin = ("all" if filter_by_is_simulation and is_simulation else "karma")
    # render_machines, batch_machines = environment.environment().submitter.machine_types
    machine_types_all_plugins = environment.environment().submitter.machine_types
    render_machines = machine_types_all_plugins.get("render",dict()).get(plugin,dict())
    batch_machines  = machine_types_all_plugins.get("sim",dict()).get("all")
    if filter_by_is_simulation:
        if is_simulation:
            machine_types_response = batch_machines
        else:
            machine_types_response = render_machines
    else:
        machine_types_response = render_machines
        for machine in batch_machines:
            skip = False
            for render_machine in render_machines:
                if machine["id"] == render_machine["id"]:
                    skip = True
                    break
            if not skip:
                machine_types_response.append(machine)

    if category == EnvoyClient.MACHINE_CATEGORY_GPU:
        return [response for response in machine_types_response if response["gpu"]]
    elif category == EnvoyClient.MACHINE_CATEGORY_CPU:
        return [response for response in machine_types_response if not response["gpu"]]
    else:
        return [response for response in machine_types_response]


# TODO: For Adam: move to environment
def getUserSettingsFilePath():
    """Get the file path for the user settings file.

    Returns:
        Path: The full path to the user settings file.
    """
    hip_file_dir = Path(hou.hipFile.path()).parent
    hip_file_basename = hou.hipFile.basename().rpartition(".")[0]
    settings_file = hip_file_dir / constants.PREFLIGHT.config_directory_name / (
                hip_file_basename + constants.PREFLIGHT.user_settings_file_suffix)
    return settings_file


def saveConfig(namespace, settings, filename):
    """Save the settings to a JSON file under a namespace key.

    This function takes the serialized settings and saves them to a specified
    JSON file under the given namespace key. If the file already exists, it loads
    the existing configuration and updates it with the new settings.

    Args:
        namespace (str): The namespace under which the settings are to be saved.
        settings (dict): The serialized settings to be saved.
        filename (str): The name of the file to save the configuration to.
    """
    file_path = Path(filename)

    # Load existing config if it exists
    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as f:
            try:
                config = json.load(f)
            except json.JSONDecodeError:
                config = {}
    else:
        config = {}

    config[namespace] = settings

    # Save back to file
    if not Path(file_path).parent.exists():
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)


def loadConfig(namespace, filename):
    """Load the configuration settings from a JSON file under a namespace key.

    This function loads a specified JSON file and retrieves the serialized
    settings under the given namespace key. If the file does not exist or the
    JSON is invalid, the function returns an empty dictionary.

    Args:
        namespace (str): The namespace under which the settings are stored.
        filename (str): The name of the file to load the configuration from.

    Returns:
        dict: The serialized settings for the namespace, or an empty dictionary if the file does not exist or is invalid.
    """
    file_path = Path(filename)

    if not file_path.exists():
        return {}

    with file_path.open("r", encoding="utf-8") as file:
        try:
            config = json.load(file)
        except json.JSONDecodeError:
            return {}

    return config.get(namespace, {})


def jobFrameSpecToFileFrameSpec(frame_spec):
    """Convert a job frame spec to a file frame spec.

    The job frame spec is in the format "start end step" (1 100 1) and the file
    frame spec is in the format "1-100x1". If the step is 1, then the x1 is
    excluded and the format is "1-100".

    Args:
        frame_spec (str): The frame spec to convert.

    Returns:
        str: The converted frame spec.
    """
    start = frame_spec.split(" ")[0]
    end = frame_spec.split(" ")[1]
    step = frame_spec.split(" ")[2]
    if int(step) == 1:
        return f"{start}-{end}"
    return f"{start}-{end}x{step}"


def comparePaths(path1, path2):
    """
    Compare two filesystem paths.

    Args:
        path1 (str): The first path to compare.
        path2 (str): The second path to compare.

    Returns:
        bool: True if the paths are the same, False otherwise.
    """
    p1 = Path(path1).resolve()
    p2 = Path(path2).resolve()
    return p1 == p2


def hashFilePaths(file_paths):
    """Generate a hash of a list of file paths."""
    hasher = hashlib.sha256()
    for path in sorted(file_paths):
        hasher.update(str(path).encode("utf-8"))
    return hasher.hexdigest()


def decodexLoad(value):
    """Decode the xload value into upload and download status.

    This function takes an integer value and decodes it into two boolean values
    representing the upload and download status.

    Args:
        value (int): The xload value to decode. Expected values are:
                     0 - Neither upload nor download
                     1 - Download only
                     2 - Upload only
                     3 - Both upload and download

    Returns:
        tuple: A tuple containing two boolean values:
               (upload_status, download_status)
    """
    if not value:
        value = 0

    if value == 0:
        return False, False
    elif value == 1:
        return False, True
    elif value == 2:
        return True, False
    elif value == 3:
        return True, True


def getParmLanguage(parm=None):
    """Determine the language of a parameter's expression.

    This function attempts to identify the expression language of a given parameter.
    It checks for various conditions such as the presence of keyframes and backticks
    to determine the appropriate language.

    Args:
        parm (hou.Parm, optional): The parameter to check. Defaults to None.

    Returns:
        str: The name of the expression language.
    """
    language = "Literal" if parm else "None"
    try:
        language = parm.expressionLanguage().name()
    except:
        try:
            if len(parm.keyframes()) > 1:
                language = "Keyframed"
            else:
                raise
        except:
            # THIS IS LITERAL
            with contextlib.suppress(Exception):
                if '`' in parm.unexpandedString():
                    language = "Backticked"
    return language


def getAssetStatusMessages(file_node):
    """Generate status messages for a given asset based on its properties.

    This function evaluates various properties of the asset and generates
    corresponding status messages. The messages are categorized into different
    status levels such as info, warning, error, disable, and special.

    Args:
        file_node (FileTreeNode): The file tree node object to evaluate.

    Returns:
        dict: A dictionary where keys are status levels and values are lists of
              tuples containing the status type and message.
    """
    status_messages = {}

    if not file_node.validateForbiddenLinuxPaths():
        status_messages.setdefault(1, []).append((ui_constants.STATUS_ERROR, "This is a forbidden path. Files will not be uploaded and results will not be written to forbidden paths."))
    else:
        if file_node.extra:
            status_messages.setdefault(1,[]).append((ui_constants.STATUS_SPECIAL, "This path was not detected in the scene file and has been added manually."))

        if not file_node.isDir:
            if not file_node.anyExists:
                status_messages.setdefault(4,[]).append((ui_constants.STATUS_ERROR, "All of the selected files are missing locally."))
            elif not file_node.exists and file_node.anyExists:
                status_messages.setdefault(3,[]).append((ui_constants.STATUS_WARN, "Some of the selected files are missing locally."))

            if file_node.isHip and not file_node.extra:
                status_messages.setdefault(1,[]).append((ui_constants.STATUS_INFO, "This file is required to make changes to the scene."))

            if not file_node.validateBadCharacters():
                status_messages.setdefault(5,[]).append((ui_constants.STATUS_WARN, "This file path contains special characters, which may fail remotely."))

    return status_messages


def formatNumber(value):
    """
    Remove trailing zeroes and decimal point for floats and whole numbers, respectively
    """
    value = str(value)
    value = value.rstrip("0") if "." in value else value
    value = value[:-1] if value[-1] == "." else value

    return value


def chunkFrameSpec(framespec,framestep=1.0,chunksize=1000000,skipframespec=None,intersectframespec=None,mode="normal", max_index=None):
    """
    Return an exanded list of frames based on an initial framespec,
    split into comma separated list of range chunks

    ARGS: framespec="1-4,7,8,10", framestep=.5, chunksize=10,skipframespec="3-4,7"

    :param framespec:       Incoming frame spec (i.e. 1-5,7,9-13)
    :param framestep:       Frame step for the chunked frame spec
    :param chunksize:       Maximum size for one chunk (i.e. 1-5)
    :param skipframespec:   Skip frames in this framespec
    :return:                Return a comma separated string of frame ranges, separated into chunks
    """
    def xfrange(*args, **kwargs):
        """A float range generator."""
        start = 0.0
        step = 1.0

        inclusive = kwargs.get("inclusive",False)

        arg_length = len(args)
        if arg_length == 1:
            end = args[0]
        elif arg_length == 2:
            start, end = args
        elif arg_length == 3:
            start, end, step = args
            if step == 0.0:
                raise ValueError("step must not be zero")
        else:
            raise TypeError("frange expects 1-3 arguments, got %d" % arg_length)

        v = start
        while True:
            if inclusive:
                if (step > 0 and v > end) or (step < 0 and v < end):
                    return
            else:
                if (step > 0 and v >= end) or (step < 0 and v <= end):
                    return
            yield v
            v += step

    def chunks(full_list, chunksize=1):
        """ Split ranges into smaller chunks """

        if chunksize < 1:
            chunksize = 1

        return [full_list[i:i + chunksize] for i in range(0, len(full_list), chunksize)]

    def expandFrameSpec(framespec,framestep=1.0):
        """
        Expand initial frame spec into a list of all integers in the list
        i.e. convert "1-4,7-8,10" into [1,2,3,4,7,8,10]
        """

        if framestep <= 0:
            raise errors.FrameSpecError("Could not parse frame specification: \n > %s\n\nFrame step is less "
                                                "than or equal to 0 (Actual value: %s)" % (framespec, framestep))

        expandedframespec = []
        frameranges = framespec.split(",")

        for framerange in frameranges:
            # if framerange == "": continue

            framerangeparts = re.split("(?<=\d)-",framerange)
            lenrange = len(framerangeparts)
            try:
                if lenrange == 1:
                    expandedframespec.append(float(framerange))

                elif lenrange > 1:
                    start = float(framerangeparts[0])
                    end = float(framerangeparts[-1])
                    expandedframespec += list(xfrange(start, end, framestep, inclusive=True))

            except TypeError as e:
                raise errors.FrameSpecError("Could not parse frame specification: \n > %s\n\n%s" % (framespec, str(e)))
            except ValueError as e:
                raise errors.FrameSpecError("Could not parse frame specification: \n > %s\n\n%s" % (framespec, str(e)))

        floatframes = [frame for frame in sorted(set(expandedframespec))]
        frames = []
        for frame in floatframes:
            frames.append(frame)

        if len(frames) == 0 and not not framespec:
            raise errors.FrameSpecError("Could not expand frame specification: [ %s ] with frame step [ %s ]" % (framespec, framestep))

        return frames

    def groupranges(framelist):
        """
        Identify ranges from a sequential list of integers
          i.e. convert [1,2,3,4,7,8,10] into [(1,4),(7,8),(10)]
        """
        for a, b in itertools.groupby(framelist, lambda x, y=itertools.count(): next(y)-x):
            grouped = list(b)
            yield (frame for frame in [grouped[0], grouped[-1]][:len(grouped)])

    def collapseFrameSpec(framelist, framestep=1.0):
        """
        Convert an expanded framespec back into its desired collapsed state (i.e. 1,2,3,5,6,7 into 1-3,5-7)
        """
        rangelist = []
        collapsedrange = [list(x) for x in groupranges(framelist)]
        for subrange in collapsedrange:
            if len(subrange) > 1:
                start = subrange[0]
                end = subrange[1]

                for chunk in chunks(list(xfrange(start, end+1))):
                    if chunk[0] != chunk[-1]:
                        # rangelist.append("%s-%s" % (formatNumber(chunk[0]*framestep), formatNumber(chunk[-1]*framestep)))
                        rangelist.append("%s-%s" % (formatNumber(chunk[0]), formatNumber(chunk[-1])))
                    else:
                        # rangelist.append("%s" % formatNumber(chunk[0]*framestep))
                        rangelist.append("%s" % formatNumber(chunk[0]))

            else:
                # rangelist.append("%s" % formatNumber(subrange[0]*framestep))
                rangelist.append("%s" % formatNumber(subrange[0]))

        return ",".join(rangelist)

    def expandSubframeFrameSpec(framespec, default_framestep=1.0, skipframespec=None):
        expanded_group = []
        for framespec_part in framespec.split(","):
            # framespec_part_bits = framespec_part.split("x")
            framespec_part_bits = re.split("[:x]",framespec_part)
            framespec_part_range = framespec_part_bits[0]
            framespec_part_step = default_framestep

            try:
                framespec_part_step = float(framespec_part_bits[1])
            except:
                pass

            expanded_framespec = expandFrameSpec(framespec_part_range, framespec_part_step)
            expanded_group.append((expanded_framespec,framespec_part_step))

        frame_set = set()
        for expanded in expanded_group:
            for frame in collapseFrameSpec(expanded[0], expanded[1]).split(","):
                frame_set.add(float(frame))

        if skipframespec is not None:
            expanded_skip_group = []
            for framespec_part in skipframespec.split(","):
                # framespec_part_bits = framespec_part.split("x")
                framespec_part_bits = re.split("[:x]",framespec_part)
                framespec_part_range = framespec_part_bits[0]
                framespec_part_step = default_framestep

                try:    framespec_part_step = float(framespec_part_bits[1])
                except: pass

                expanded_skip_group.append((expandFrameSpec(framespec_part_range, framespec_part_step),framespec_part_step))

            skip_frame_set = set()
            for expanded_skip in expanded_skip_group:
                for frame in collapseFrameSpec(expanded_skip[0], expanded_skip[1]).split(","):
                    skip_frame_set.add(float(frame))

            frame_set -= skip_frame_set

        expanded = sorted(list(frame_set),key=natural_sort_key)

        return expanded

    def collectFrameList(expanded):
        frame_lists = {}
        last_framestep = None
        frame_list = []
        if len(expanded) == 1:
            frame_list.append(expanded[0])
            last_framestep = 1
        else:
            for frame_i in range(len(expanded)-1):
                curframe = float(expanded[frame_i])
                nextframe = float(expanded[frame_i+1])

                cur_framestep = nextframe-curframe
                if last_framestep is None: last_framestep = cur_framestep

                if cur_framestep == last_framestep:
                    frame_list.append(curframe)

                    if frame_i == len(expanded)-2:
                        frame_list.append(nextframe)

                else:
                    next_framestep = None
                    try:
                        next_nextframe = float(expanded[frame_i+2])
                        next_framestep = next_nextframe - nextframe
                    except: pass

                    if next_framestep == cur_framestep:
                        if frame_list: frame_lists.setdefault(last_framestep,[]).append(frame_list)

                        frame_list = []
                        frame_list.append(curframe)

                    else:
                        frame_list.append(curframe)

                        if frame_i == len(expanded)-2:
                            if frame_list: frame_lists.setdefault(last_framestep,[]).append(frame_list)
                            frame_list = []
                            frame_list.append(nextframe)

                            last_framestep = cur_framestep

                        if frame_list: frame_lists.setdefault(last_framestep,[]).append(frame_list)
                        frame_list = []

                last_framestep = cur_framestep

        if frame_list: frame_lists.setdefault(last_framestep,[]).append(frame_list)

        frame_list_ordered = []
        for frame_step, frame_list_group in frame_lists.items():
            for frame_list in frame_list_group:
                frame_list_ordered.append((frame_list,frame_step))

        frame_list_ordered.sort(key=lambda frame_group: frame_group[0][0])

        return frame_list_ordered

    def collapseSubframeFrameSpec(expanded):
        range_chunks = []

        expanded = sorted(list(set(expanded)))
        for frame_group in collectFrameList(expanded):
            frame_list = frame_group[0]
            frame_step = frame_group[1]
            for chunk in chunks(frame_list,chunksize):
                chunk_len = len(chunk)
                if chunk_len == 1:
                    range_chunks.append(formatNumber(chunk[0]))
                else:
                    range_chunk = "%s-%s" % (formatNumber(chunk[0]), formatNumber(chunk[-1]))
                    if frame_step != 1:
                        range_chunk += "x%s" % formatNumber(frame_step)
                    range_chunks.append(range_chunk)

        return ",".join(range_chunks)

    if mode == "collapsed":
        expanded = framespec
    else:
        expanded = expandSubframeFrameSpec(framespec=framespec,
                                           default_framestep=framestep,
                                           skipframespec=skipframespec)
    if intersectframespec:
        b_expanded = expandSubframeFrameSpec(framespec=intersectframespec,
                                             default_framestep=framestep,
                                             skipframespec=skipframespec)

        intersection = list(set(expanded) & set(b_expanded))
        expanded = [frame for frame in expanded if frame in intersection]

    if max_index and max_index > 0:
        expanded = expanded[:max_index]

    if mode == "expanded":  return expanded

    collapsed = collapseSubframeFrameSpec(expanded)

    return collapsed


def sizeof_fmt(num, suffix='b'):
    """Format bytes into a human-readable amount"""
    for unit in ['','k','m','g','t','p','e','z']:
        if abs(num) < 1024.0:
            return "%3.1f%s%s" % (num, unit, suffix)
        num /= 1024.0
    return "%.1f%s%s" % (num, 'y', suffix)


NSRE = re.compile('([0-9]+)')
def natural_sort_key(s, _nsre=None):
    """A sort key to sort numbers naturally."""
    if not _nsre: _nsre = NSRE

    s = str(s)

    return [int(text) if text.isdigit() else text.lower()
            for text in re.split(_nsre, s)]
