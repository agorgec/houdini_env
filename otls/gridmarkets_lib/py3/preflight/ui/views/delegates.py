import contextlib, constants

from gridmarkets import envoy_client
from gridmarkets import job
from preflight import utils
from preflight.ui import ui_constants
from preflight.ui.qt import QtCore
from preflight.ui.qt import QtGui
from preflight.ui.qt import QtWidgets


class BoldDelegate(QtWidgets.QStyledItemDelegate):
    """A delegate that renders text in bold font."""

    def paint(self, painter, option, index):
        option.font.setWeight(QtGui.QFont.Bold)
        QtWidgets.QStyledItemDelegate.paint(self, painter, option, index)


class EditableDelegate(QtWidgets.QStyledItemDelegate):
    """A delegate that provides editors for specific job attributes in a job details table."""

    def __init__(self, parent, model):
        """Initialize an EditableDelegate.

        Args:
            parent (QtWidgets.QWidget): The parent widget.
            model (QtCore.QAbstractItemModel): The model containing the job details.
        """
        super().__init__(parent)
        self.model = model

    def createEditor(self, parent, option, index):
        node = self.model.job_tree_node
        job_table = node.job_details_table
        name = job_table.getValue(index.row(), 0)

        flags = self.model.flags(index)

        if flags & QtCore.Qt.ItemFlag.ItemIsEditable:

            if name == "Max Machines":
                max_throughput = job_table.job.account.max_throughput or ui_constants.DEFAULT_MAX_THROUGHPUT

                spin_box = QtWidgets.QSpinBox(parent)
                spin_box.setMinimum(0)
                spin_box.setValue(0)
                spin_box.setMaximum(max_throughput)
                spin_box.setSuffix(f" (min: 0,  max: {str(max_throughput)}, 0 = No machine limit)")

                return spin_box

            if name == "Machine Type":
                use_gpu = job_table.job.use_gpu
                if use_gpu:
                    category = envoy_client.EnvoyClient.MACHINE_CATEGORY_GPU
                else:
                    category = envoy_client.EnvoyClient.MACHINE_CATEGORY_CPU
                is_simulation = job_table.job.simulation
                plugin = constants.NODETYPES.general_type(job_table.job.node)
                machine_types = utils.retrieveMachineTypes(category=category, filter_by_is_simulation=True, is_simulation=is_simulation, plugin=plugin)
                # Add the default machine type
                machine_types.insert(0, {"name": ui_constants.DEFAULT_MACHINES_TEXT, "id": ""})
                current_machine_type = job_table.job.machine_type

                combo_box = QtWidgets.QComboBox(parent)

                selected_index = None
                for i, machine_type in enumerate(machine_types):
                    combo_box.addItem(machine_type["name"], machine_type["name"])
                    if current_machine_type == machine_type["name"]:
                        selected_index = i

                if selected_index is not None:
                    with contextlib.suppress(ValueError):
                        combo_box.setCurrentIndex(selected_index)

                return combo_box

            if name == "Credits Budget":
                spin_box = QtWidgets.QSpinBox(parent)
                spin_box.setMinimum(0)
                spin_box.setValue(ui_constants.DEFAULT_CREDITS_BUDGET)
                spin_box.setMaximum(9999999)
                spin_box.setSuffix(" (0 = No credits budget limit)")

                return spin_box

            if name == "Credits Budget Action":
                combo_box = QtWidgets.QComboBox(parent)

                budget_actions = [job.Job.CREDITS_BUDGET_ACTION_ALERT,
                                  job.Job.CREDITS_BUDGET_ACTION_STOP,
                                  job.Job.CREDITS_BUDGET_ACTION_SUSPEND]

                for budget_action in budget_actions:
                    combo_box.addItem(budget_action, budget_action)

                with contextlib.suppress(ValueError):
                    value = job_table.getValue(index.row(), 1)
                    index = budget_actions.index(value)
                    combo_box.setCurrentIndex(index)

                return combo_box

        return super().createEditor(parent, option, index)
