import gridmarkets
from preflight import utils
from preflight.ui import ui_constants
from utility import account


def str_formatter(value):
    return value


def frames_formatter(value):
    return value


def list_formatter(value):
    if not value:
        return "[]"
    return ui_constants.LIST_STRING_SEPARATOR.join(value)


def bool_formatter(value):
    return str(value).capitalize()


def version_formatter(value):
    return f"hou:{value}"


def machine_type_formatter(value):
    """Translate the machine type id to the machine type name."""
    if value == "":
        return ui_constants.DEFAULT_MACHINES_TEXT
    machine_types = utils.retrieveMachineTypes()
    machine_type = [machine for machine in machine_types if machine["id"] == value]
    if machine_type:
        return machine_type[0]["name"]


def translate_version(value):
    return value.replace("hou:", "").strip()


def translate_max_machines(value):
    return int(value)


def translate_machine_type(value):
    """Translate the machine type name to the machine type id."""
    if value == ui_constants.DEFAULT_MACHINES_TEXT:
        return ""
    machine_types = utils.retrieveMachineTypes()
    machine_type = [machine for machine in machine_types if machine["name"] == value]
    if machine_type:
        return machine_type[0]["id"]


def translate_credits_budget(value):
    return int(value)


def translate_credits_budget_action(value):
    return value


class JobDetailsTable:
    """A table containing job details and providing methods to access and modify them.

    Attributes:
        _FIELDS (list): A list of tuples defining the fields in the table.
        _ATTR_LOOKUP (dict): A dictionary mapping row indices to attribute names.
        _LABEL_LOOKUP (dict): A dictionary mapping row indices to labels.
        _FORMATTER_LOOKUP (dict): A dictionary mapping attribute names to formatter functions.
        _EDITABLE_LOOKUP (dict): A dictionary mapping attribute names to their editability.
        _TRANSLATOR_LOOKUP (dict): A dictionary mapping attribute names to translator functions.
    """
    _FIELDS = [
        ("node_name", "Node Name", str_formatter, False, None),
        ("rop_nodepath", "Node Path", str_formatter, False, None),
        ("rop_nodetype", "Node Type", str_formatter, False, None),
        ("frames", "Frames", frames_formatter, False, None),
        ("take", "Take", str_formatter, False, None),
        ("dependencies", "Dependencies", list_formatter, False, None),
        ("output_path", "Output Path", list_formatter, False, None),
        ("simulation", "Simulation", bool_formatter, False, None),
        ("sim_preview", "Sim Preview", bool_formatter, False, None),
        ("download_output", "Download Output", str_formatter, False, None),
        # ("renderer_disk_file", "Renderer Disk File", str_formatter, False, None),
        ("app_version", "Requested Versions", version_formatter, False, None),
        ("selected_version", "Selected Versions", version_formatter, True, translate_version),
        ("instances", "Max Machines", str_formatter, True, translate_max_machines),
        ("machine_type", "Machine Type", machine_type_formatter, True, translate_machine_type),
        ("credits_budget", "Credits Budget", str_formatter, True, translate_credits_budget),
        ("credits_budget_action", "Credits Budget Action", str_formatter, True, translate_credits_budget_action),
    ]

    _ATTR_LOOKUP = {i: field[0] for i, field in enumerate(_FIELDS)}
    _LABEL_LOOKUP = {i: field[1] for i, field in enumerate(_FIELDS)}
    _FORMATTER_LOOKUP = {field[0]: field[2] for field in _FIELDS}
    _EDITABLE_LOOKUP = {field[0]: field[3] for field in _FIELDS}
    _TRANSLATOR_LOOKUP = {field[0]: field[4] for field in _FIELDS}

    def __init__(self, gmjob):
        """Initialize a JobDetailsTable.

        Args:
            gmjob (GridMarketsJob): The job object containing the details.
        """
        self.job = gmjob

    def getValue(self, row, column):
        """Get the value of a cell in the table.

        Args:
            row (int): The row index.
            column (int): The column index.

        Returns:
            str: The value of the cell.
        """
        attr = self._ATTR_LOOKUP[row]
        return self._LABEL_LOOKUP[row] if column == 0 else self._FORMATTER_LOOKUP[attr](getattr(self.job, attr))

    def isEditable(self, row, column):
        """Check if a cell is editable.

        Args:
            row (int): The row index.
            column (int): The column index.

        Returns:
            bool: True if the cell is editable, False otherwise.
        """
        return column != 0 and self._EDITABLE_LOOKUP[self._ATTR_LOOKUP[row]]

    def setValue(self, row, value):
        """Set the value of a cell in the table.

        Args:
            row (int): The row index.
            value (str): The value to set.
        """
        attr = self._ATTR_LOOKUP[row]
        translator = self._TRANSLATOR_LOOKUP.get(attr)
        if not translator:
            setattr(self.job, attr, value)
        else:
            setattr(self.job, attr, translator(value))

    def numAttributes(self):
        """Get the number of attributes in the table.

        Returns:
            int: The number of attributes.
        """
        return len(self._FIELDS)

    def __repr__(self):
        return f"JobDetailsTable(job={self.job.job_id!r})"


class GridMarketsJob:
    """Represents a job in GridMarkets."""

    def __init__(
            self,
            job_id,
            node,
            name,
            frames,
            app_version,
            app="hou",
            take=None,
            dependencies=None,
            plugins=None,
            output_path=None,
            simulation=False,
            sim_preview=False,
            download_output="True",
            renderer_disk_file="NA",
            use_gpu=False,
            instances=0,
            machine_type=None,
            credits_budget=0,
            credits_budget_action=gridmarkets.Job.CREDITS_BUDGET_ACTION_ALERT,
        ):
        """Initialize a GridMarketsJob.

        Args:
            job_id (str): The uuid of the job.
            node (hou.Node): The Houdini node associated with the job.
            name (str): The name of the job.
            frames (str): The frame associated with the job in form start end step (Example '1 240 1').
            app_version (str): The requested Houdini version.
            app (str): The requested application. Defaults to 'hou'.
            take (str, optional): The render take associated with the job. Defaults to None.
            dependencies (list, optional): The dependencies of the job. Defaults to None.
            plugins (dict, optional): The plugins associated with the job. Defaults to None.
            output_path (list[str], optional): The output path for the job. Defaults to None.
            simulation (bool): Whether the job is a simulation. Defaults to False.
            sim_preview (bool): Whether the job is a simulation preview. Defaults to False.
            download_output (str, optional): Whether to download the output. Defaults to 'True'.
            renderer_disk_file (str, optional): The renderer disk file. Defaults to 'NA'.
            use_gpu (bool): Whether to use a GPU machine. Defaults to False.
            instances (int): The maximum number of machines. Defaults to 0.
            machine_type (str, optional): The type of machine. Defaults to None.
            credits_budget (int): The credits budget. Defaults to 0.
            credits_budget_action (str): The action to take when the credits budget is reached.
        """
        self.job_id = job_id
        self.node = node
        self.name = name
        self.frames = frames
        self.app_version = app_version
        self.app = app
        self.take = take
        self.dependencies = dependencies if dependencies is not None else []
        self.plugins = plugins if plugins is not None else {}
        self.output_path = output_path if output_path is not None else []
        self.simulation = simulation
        self.sim_preview = sim_preview
        self.download_output = download_output
        self.renderer_disk_file = renderer_disk_file
        self.use_gpu = use_gpu
        self.instances = instances
        self.machine_type = machine_type
        self.credits_budget = credits_budget
        self.credits_budget_action = credits_budget_action

        self.account = account.loadAccountInfo()

        self.selected_version = self.app_version
        self.node_name = self.node.name()
        self.rop_nodepath = self.node.path()
        self.rop_nodetype = self.node.type().name()

    def __repr__(self):
        return (f"GridMarketsJob(job_id={self.job_id!r}, node={self.node!r}, name={self.name!r}, frames={self.frames!r}, "
                f"app_version={self.app_version!r}, app={self.app!r}, take={self.take!r}, dependencies={self.dependencies!r}, "
                f"plugins={self.plugins!r}, output_path={self.output_path!r}, simulation={self.simulation!r}, "
                f"sim_preview={self.sim_preview!r}, download_output={self.download_output!r}, renderer_disk_file={self.renderer_disk_file!r}, "
                f"use_gpu={self.use_gpu!r}, instances={self.instances!r}, machine_type={self.machine_type!r}, "
                f"credits_budget={self.credits_budget!r}, credits_budget_action={self.credits_budget_action!r})")