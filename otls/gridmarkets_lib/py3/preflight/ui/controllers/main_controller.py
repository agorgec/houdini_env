import contextlib
import re
from pathlib import Path

import hou

import constants
from gridmarkets import errors
from preflight import submission
from preflight import utils
from preflight.models.file_dependencies import createGMAssetsFromUnexpandedPaths
from preflight.models.file_tree import FileTree
from preflight.models.file_tree import injectEnvVarsSuffixToNodes
from preflight.ui import ui_constants
from preflight.ui import utils as ui_utils
from preflight.ui.controllers import ControllerType
from preflight.ui.controllers.warning_controller import PreflightWarningController
from preflight.ui.models.warning_model import PreflightWarningModel
from preflight.ui.qt import QtCore
from preflight.ui.views.warning_view import PreflightWarningGUI
from preflight.utils import logger


class PreflightMainController:
    """The main controller for the preflight UI."""

    def __init__(self, view, model, sub_controllers):
        """Initialize the PreflightMainController.

        Args:
            view (preflight.ui.views.main_view.PreflightView): The view component of the MVC architecture.
            model (preflight.ui.models.main_model.PreflightProjectModel): The model component of the MVC architecture.
            sub_controllers (dict): A dictionary of sub-controllers used by the main controller.
        """
        self.model = model
        self.view = view
        self.sub_controllers = sub_controllers
        self.file_tree_controller = self.sub_controllers[ControllerType.FILE_TREE]
        self.file_details_controller = self.sub_controllers[ControllerType.FILE_DETAILS]
        self.file_parm_controller = self.sub_controllers[ControllerType.FILE_PARM]
        self.job_tree_controller = self.sub_controllers[ControllerType.JOBS_TREE]
        self.job_details_controller = self.sub_controllers[ControllerType.JOBS_DETAILS]
        self.env_vars_controller = self.sub_controllers[ControllerType.ENV_VARS]

        warning_view = PreflightWarningGUI(parent=self.view)
        warning_model = PreflightWarningModel(list(map(lambda x: getattr(x, "serialize"), self.model.project.warnings)))
        self.warning_controller = PreflightWarningController(warning_view, warning_model)

        self.connectSignals()
        self.initializeValues()

    def connectSignals(self):
        """Connect signals to their respective slots."""
        # Buttons
        self.view.ui.but_savequit.clicked.connect(self.saveQuit)
        self.view.ui.but_cancel.clicked.connect(self.cancel)
        self.view.ui.but_okay.clicked.connect(self.submit)
        self.view.ui.but_help.clicked.connect(self.openHelp)
        self.view.add_additional_files_action.triggered.connect(self.addExtraFile)
        self.view.add_additional_dirs_action.triggered.connect(self.addExtraDir)
        self.view.ui.but_file_remove.clicked.connect(self.removeExtraFile)
        self.view.ui.but_warnings.clicked.connect(self.openWarningsDialog)

        # File Tree Controller
        self.file_tree_controller.item_clicked.connect(self.fileTreeItemClicked)
        self.file_tree_controller.model.dataChanged.connect(self.fileTreeItemModified)

        # File Details
        self.view.ui.select_frames_upload.textEdited.connect(lambda: self.validateSelectedFramesText("upload"))
        self.view.ui.select_frames_download.textEdited.connect(lambda: self.validateSelectedFramesText("download"))
        self.view.ui.select_frames_upload.editingFinished.connect(self.uploadFramesEdited)
        self.view.ui.select_frames_download.editingFinished.connect(self.downloadFramesEdited)

        # Job Tree Controller
        self.job_tree_controller.item_clicked.connect(self.jobTreeItemClicked)

        # Upload Files and Create Render Jobs
        # Connect input fields to update the model
        self.view.ui.tog_upload_files.clicked.connect(self.toggleUploadFiles)
        self.view.ui.tog_create_jobs.clicked.connect(self.toggleStartRenderJobs)
        # Connect model signals to update the UI
        self.model.upload_files_changed.connect(self.uploadFilesChanged)
        self.model.start_render_jobs_changed.connect(self.startRenderJobsChanged)

        # Project Settings
        self.view.ui.project_name.textEdited.connect(lambda: self.validateProjectFieldText("project_name"))
        self.view.ui.submission_label.textEdited.connect(lambda: self.validateProjectFieldText("submission_label"))
        self.view.ui.submission_comment.textEdited.connect(lambda: self.validateProjectFieldText("submission_comment"))
        # Connect input fields to update the model
        self.view.ui.project_name.editingFinished.connect(lambda: setattr(self.model, "project_name", self.view.getProjectName()))
        self.view.ui.submission_label.editingFinished.connect(lambda: setattr(self.model, "submission_label", self.view.getSubmissionLabel()))
        self.view.ui.submission_comment.editingFinished.connect(lambda: setattr(self.model, "submission_comment", self.view.getSubmissionComment()))
        # Connect model signals to update the UI
        self.model.project_name_changed.connect(self.projectNameChanged)
        self.model.submission_label_changed.connect(self.submissionLabelChanged)
        self.model.submission_comment_changed.connect(self.submissionCommentChanged)

    def initializeValues(self):
        """Initialize the values in the view."""
        # File Tree
        self.updateUploadFilesTotal()
        self.view.setStatus1Info("")
        self.view.setStatus2Info("")
        self.view.setStatus3Info("")

        # Job Tree
        self.view.setTotalJobs(self.job_tree_controller.model.job_tree.getNumOfJobs())

        # Upload Files and Start Render Jobs
        self.uploadFilesChanged(self.model.upload_files)
        self.startRenderJobsChanged(self.model.start_render_jobs)

        # Project Settings
        self.view.setProjectNamePlaceholder(self.model.default_project_name)
        self.view.setSubmissionLabelPlaceholder(self.model.default_submission_label)
        self.projectNameChanged(self.model.project_name)
        self.submissionLabelChanged(self.model.submission_label)
        self.submissionCommentChanged(self.model.submission_comment)
        self.validateProjectFieldText("project_name")
        self.validateProjectFieldText("submission_label")
        self.validateProjectFieldText("submission_comment")

        # Warnings Button
        self.view.hideWarningsButton()
        if self.model.project.warnings:
            self.view.showWarningsButton()

    def show(self):
        """Show the view."""
        self.view.show()
        self.view.setWindowState(
            self.view.windowState() & ~QtCore.Qt.WindowState.WindowMinimized | QtCore.Qt.WindowState.WindowActive
        )
        self.view.activateWindow()
        logger.debug("Showing Preflight UI")

    def projectNameChanged(self, value):
        """Update the project name in the view.

        This method updates the project name field in the view with the given value.
        It temporarily blocks signals to prevent recursive updates.

        Args:
            value (str): The new project name to set in the view.
        """
        self.view.ui.project_name.blockSignals(True)
        self.view.setProjectName(value)
        self.view.ui.project_name.blockSignals(False)
        logger.debug(f"Project name changed to: {value}")

    def submissionLabelChanged(self, value):
        """Update the submission label in the view.

        This method updates the submission label field in the view with the given value.
        It temporarily blocks signals to prevent recursive updates.

        Args:
            value (str): The new submission label to set in the view.
        """
        self.view.ui.submission_label.blockSignals(True)
        self.view.setSubmissionLabel(value)
        self.view.ui.submission_label.blockSignals(False)
        logger.debug(f"Submission label changed to: {value}")

    def submissionCommentChanged(self, value):
        """Update the submission comment in the view.

        This method updates the submission comment field in the view with the given value.
        It temporarily blocks signals to prevent recursive updates.

        Args:
            value (str): The new submission comment to set in the view.
        """
        self.view.ui.submission_comment.blockSignals(True)
        self.view.setSubmissionComment(value)
        self.view.ui.submission_comment.blockSignals(False)
        logger.debug(f"Submission comment changed to: {value}")

    def uploadFilesChanged(self, value):
        """Update the upload files status in the view.

        This method updates the upload files status in the view with the given value.
        It temporarily blocks signals to prevent recursive updates.

        Args:
            value (bool): The new upload files status to set in the view.
        """
        self.view.ui.tog_upload_files.blockSignals(True)
        self.view.setUploadFilesStatus(value)
        self.view.ui.tog_upload_files.blockSignals(False)
        logger.debug(f"Upload files changed to: {value}")

    def startRenderJobsChanged(self, value):
        """Update the Start Render Jobs status in the view.

        This method updates the Start Render Jobs status in the view with the given value.
        It temporarily blocks signals to prevent recursive updates.

        Args:
            value (bool): The new Start Render Jobs status to set in the view.
        """
        self.view.ui.tog_create_jobs.blockSignals(True)
        self.view.setStartRenderJobsStatus(value)
        self.view.ui.tog_create_jobs.blockSignals(False)
        logger.debug(f"Start Render Jobs changed to: {value}")

    def updateFileDetails(self, selected_file_tree_node):
        """Update the file details view based on the selected file tree node.

        This method updates the file details view with information from the selected file tree node.
        If the selected file tree node is a directory, it disables the file details view. If it's
        a file, it enables and populates the file details view with the file tree node's data.

        Args:
            selected_file_tree_node (FileTreeNode): The node selected in the file tree.
        """
        if selected_file_tree_node is None:
            self.view.disableFileDetails()
            return

        if selected_file_tree_node.isDir:
            self.view.disableFileDetails()
            self.file_details_controller.view.setEnabled(False)
            self.file_details_controller.model.loadNode(None)
        else:
            self.view.enableNumberOfFiles(len(selected_file_tree_node.getUploadFiles()))
            self.view.enableFileSize(utils.sizeof_fmt(selected_file_tree_node.size) if selected_file_tree_node.size else "0.0b")
            self.view.enableUploadFrames(selected_file_tree_node.uploadFrameSpec if not selected_file_tree_node.uploadFrameSpecIsDefault else "", selected_file_tree_node.defaultFrameSpec)
            self.view.enableDownloadFrames(selected_file_tree_node.downloadFrameSpec if not selected_file_tree_node.downloadFrameSpecIsDefault else "")
            if selected_file_tree_node.upload:
                self.view.enableUploadFramesLabel()
            else:
                self.view.disableUploadFramesLabel()
            if selected_file_tree_node.download:
                self.view.enableDownloadFramesLabel()
            else:
                self.view.disableDownloadFramesLabel()
            self.file_details_controller.view.setEnabled(True)
            self.file_details_controller.model.loadNode(selected_file_tree_node)
        self.updateUploadFilesTotal()

    def updateFileParm(self, selected_file_tree_node):
        """Update the file parameter view based on the selected file tree node.

        This method updates the file parameter view with information from the selected file
        tree node. If the selected file tree node is a directory, it shows the directory
        controls and hides the pattern controls. If it's a file, it shows the pattern controls
        and hides the directory controls.

        Args:
            selected_file_tree_node (FileTreeNode): The node selected in the file tree.
        """
        self.view.ui.frame_pattern_controls.setVisible(True)
        self.view.ui.frame_dir_controls.setVisible(False)
        if selected_file_tree_node.isDir:
            self.view.ui.frame_pattern_controls.setVisible(False)
            self.view.ui.frame_dir_controls.setVisible(True)
            self.file_parm_controller.model.loadNode(None)
        else:
            self.view.ui.frame_pattern_controls.setVisible(True)
            self.view.ui.frame_dir_controls.setVisible(False)
            self.file_parm_controller.model.loadNode(selected_file_tree_node)

    def updateUploadFilesTotal(self):
        """Update the total number and size of files to be uploaded."""
        self.view.setTotalUploadFilesNumber(self.file_tree_controller.model.file_tree.totalUploadFiles())
        self.view.setTotalUploadFilesSize(utils.sizeof_fmt(self.file_tree_controller.model.file_tree.totalUploadSize()))

    def updateEnvVarsTable(self, selected_file_tree_node):
        """Update the environment variables table based on the selected file tree node.

        This method updates the environment variables table with information from the selected item.
        If the selected item is a directory, it disables the environment variables table. If the selected
        item is a file, it enables and populates the environment variables table with the item's data.

        Args:
            selected_file_tree_node (FileTreeNode): The node selected in the file tree.
        """
        self.env_vars_controller.model.beginResetModel()
        self.env_vars_controller.model.endResetModel()
        self.env_vars_controller.clearSelection()

        if selected_file_tree_node.isDir:
            self.env_vars_controller.model.load(selected_file_tree_node.path)

    def pushFileTreeChangesToJobTree(self, file_tree_node):
        """Some data in the file tree needs to be connected to the job tree and update it.

        For example, when the Download toggle is changed on an Output Path, the job's Download Output
        needs to be updated.

        Args:
            file_tree_node (FileTreeNode): The node in the file tree that was modified.
        """
        # Get the job nodes that need to be updated based on the job id of the file tree node
        job_ids = [job.job_id for job in file_tree_node.jobs]
        jobs_nodes_to_update = [job for job in self.job_tree_controller.model.job_tree.root.children if job.job_details_table.job.job_id in job_ids]
        for job_node in jobs_nodes_to_update:
            output_paths = job_node.job_details_table.job.output_path
            # Add the current path to the output paths if it is marked for download
            if file_tree_node.download:
                if file_tree_node.path not in output_paths:
                    logger.debug(f"Adding output path: {file_tree_node.path}")
                    output_paths.append(file_tree_node.path)
            # Remove the current path from the output paths if download was disabled
            else:
                if file_tree_node.path in output_paths:
                    logger.debug(f"Removing output path: {file_tree_node.path}")
                    output_paths.remove(file_tree_node.path)

            # If the last job was removed, set the download output to False
            if not output_paths:
                logger.debug("No output paths found, download output is now False")
                job_node.job_details_table.job.download_output = "False"
                continue

            # Check if all output paths are marked for download
            file_nodes = [file_tree_node.tree.findNode(list(Path(output_path).parts)) for output_path in output_paths]
            download_states = [file_node.download for file_node in file_nodes]
            if all(download_states):
                job_node.job_details_table.job.download_output = "True"
            elif any(download_states):
                job_node.job_details_table.job.download_output = "Partial"
            else:
                job_node.job_details_table.job.download_output = "False"

    def fileTreeItemModified(self, top_left, bottom_right, roles):
        """Handle the event when an item in the file tree is modified.

        Args:
            top_left (QModelIndex): The top-left index of the changed range.
            bottom_right (QModelIndex): The bottom-right index of the changed range.
            roles (list[int]): The list of roles that were changed.
        """
        self.updateUploadFilesTotal()

        if not top_left.isValid():
            return
        # Only push to the job tree if a download checkbox was changed
        if QtCore.Qt.ItemDataRole.CheckStateRole not in roles:
            return
        file_tree_node = top_left.internalPointer()
        self.pushFileTreeChangesToJobTree(file_tree_node)

    def fileTreeItemClicked(self, index):
        """Handle the event when an item in the file tree is clicked.

        This method updates the file details and file parameter views based on the clicked item.
        It also enables or disables the remove button depending on whether the clicked item is marked as extra.

        Args:
            index (QModelIndex): The index of the clicked item in the file tree
        """
        if not index.isValid():
            return

        file_tree_node = index.internalPointer()

        self.updateFileDetails(file_tree_node)
        self.updateFileParm(file_tree_node)
        self.updateEnvVarsTable(file_tree_node)

        if file_tree_node.extra:
            self.view.enableRemoveButton()
        else:
            self.view.disableRemoveButton()

        self.setStatusMessage(file_tree_node)

    def jobTreeItemClicked(self, index):
        """Handle the event when an item in the job tree is clicked.

        This method updates the job details view based on the clicked item.

        Args:
            index (QModelIndex): The index of the clicked item in the job tree
        """
        if not index.isValid():
            return
        job_tree_node = index.internalPointer()
        self.job_details_controller.model.loadNode(job_tree_node)

    def _addExtraFile(self, select_directories=False):
        """Add additional files or directories to the file tree.

        This method opens a file dialog to select additional files or directories to be added
        to the file tree. The selected files or directories are then processed and merged
        into the existing file tree.

        Args:
            select_directories (bool, optional): If True, allows selection of directories instead of files. Defaults to False.
        """
        start_dir = hou.text.expandString("$HIP")

        index = self.file_tree_controller.local_view.currentIndex()
        if index.isValid():
            file_tree_node = self.file_tree_controller.local_view.currentIndex().internalPointer()
            start_dir = file_tree_node.path

        self.view.hide()
        selected_paths = []
        selected_paths_string = hou.ui.selectFile(start_directory=start_dir,
                                           title="Add Additional File",
                                           file_type=hou.fileType.Directory if select_directories else hou.fileType.Any,
                                           multiple_select=True,
                                           chooser_mode=hou.fileChooserMode.Read)#
        if selected_paths_string:
            if select_directories:
                for path in selected_paths_string.split(" ; "):
                    selected_paths.extend([file for file in Path(path).rglob('*') if file.is_file()])
            else:
                selected_paths = selected_paths_string.split(" ; ")

        if selected_paths:
            logger.debug(f"Selected paths: {selected_paths}")
            job_frame_spec = self.job_tree_controller.model.root.child(0).job_details_table.job.frames
            assets = createGMAssetsFromUnexpandedPaths(selected_paths,
                                                       upload=True,
                                                       download=False,
                                                       extra=True,
                                                       default_frame_spec=utils.jobFrameSpecToFileFrameSpec(job_frame_spec))
            logger.debug(f"Adding extra assets: {assets}!r")
            file_tree = FileTree(assets)
            self.file_tree_controller.model.file_tree.mergeWith(file_tree)
            injectEnvVarsSuffixToNodes(self.file_tree_controller.model.file_tree, self.env_vars_controller.model.env_vars)
            self.file_tree_controller.refreshFileTree(index)
        self.view.show()

    def addExtraFile(self):
        """Add additional files to the file tree.

        This method is a wrapper around the `_addExtraFile` method, which allows the user to add
        additional files to the file tree. It does not allow the selection of directories.
        """
        try:
            self._addExtraFile()
        except Exception as e:
            ui_utils.displayMessage("Failed to add extra file", details=e)

    def addExtraDir(self):
        """Add additional directories to the file tree.

        This method is a wrapper around the `_addExtraFile` method, which allows the user to add
        additional directories to the file tree.
        """
        try:
            self._addExtraFile(select_directories=True)
        except Exception as e:
            ui_utils.displayMessage("Failed to add extra directory", details=e)

    def removeExtraFile(self):
        """Remove an extra file from the file tree.

        This method removes a file marked as "extra" from the file tree. It ensures that only
        extra files can be removed and updates the file tree view accordingly.
        """
        index = self.file_tree_controller.local_view.currentIndex()
        if not index.isValid():
            return

        file_tree_node = index.internalPointer()
        if not file_tree_node:
            return

        try:
            # Ensure the file is marked as "extra"
            if not getattr(file_tree_node, "extra", False):
                raise errors.GridMarketsError("Cannot remove scanned files! Only extra files can be removed.")

            parent = index.parent()
            # Remove the file from the tree
            logger.debug(f"Removing extra file: {file_tree_node!r}")
            file_tree_node.remove()

            # Refresh the tree view
            self.file_tree_controller.refreshFileTree(parent)
            self.file_tree_controller.local_view.setCurrentIndex(QtCore.QModelIndex())
            self.file_tree_controller.remote_view.setCurrentIndex(QtCore.QModelIndex())

        except errors.GridMarketsError as e:
            ui_utils.displayMessage("Unable to remove extra file", details=e)

    def uploadFramesEdited(self):
        """Update the upload frame specification for the selected item.

        This method updates the upload frame specification for the currently selected item
        in the file tree based on the text input from the user.
        """
        file_tree_index = self.file_tree_controller.local_view.currentIndex()
        if not file_tree_index.isValid():
            return
        file_tree_node = file_tree_index.internalPointer()
        file_tree_node.uploadFrameSpec = self.view.ui.select_frames_upload.text()
        self.updateFileDetails(file_tree_node)

    def downloadFramesEdited(self):
        """Update the download frame specification for the selected item.

        This method updates the download frame specification for the currently selected item
        in the file tree based on the text input from the user.
        """
        file_tree_index = self.file_tree_controller.local_view.currentIndex()
        if not file_tree_index.isValid():
            return
        file_tree_node = file_tree_index.internalPointer()
        file_tree_node.downloadFrameSpec = self.view.ui.select_frames_download.text()
        self.updateFileDetails(file_tree_node)

    def toggleUploadFiles(self, checked):
        """Toggle the upload files status.

        This method toggles the upload files status in the file tree model based on the current
        status retrieved from the view. It also emits a layoutChanged signal to update the view.

        It also enables the Submit button if Upload Files is set to True, and disables the Submit button
        if both Upload Files and Start Render Jobs are set to False.
        """
        logger.debug(f"Upload Files toggled: {checked}")
        self.file_tree_controller.model.file_tree.uploadFiles = checked
        self.model.upload_files = checked
        self.file_tree_controller.model.layoutChanged.emit()
        if checked:
            self.view.enableSubmitButton()
        else:
            if not self.model.start_render_jobs:
                self.view.disableSubmitButton()

    def toggleStartRenderJobs(self, checked):
        """Toggle the Start Render Jobs status.

        This method enables or disables the Jobs tab in the view based on the current status of
        the Start Render Jobs checkbox.

        It also enables the Submit button if Start Render Jobs is set to True, and disables the Submit button
        if both Upload Files and Start Render Jobs are set to False.
        """
        logger.debug(f"Start Render Jobs toggled: {checked}")
        self.model.start_render_jobs = checked
        self.view.ui.tab_jobs.setEnabled(checked)
        if checked:
            self.view.enableSubmitButton()
        else:
            if not self.model.upload_files:
                self.view.disableSubmitButton()

    def setStatusMessage(self, file_tree_node):
        """Set the status message in the view based on the given file tree node.

        This method updates the status message labels in the view with information from the given file tree node.
        It clears all existing status messages and sets new messages based on the file tree node's status.

        Args:
            file_tree_node (FileTreeNode): The file tree node for which to set the status message.
        """
        status_boxes = [
            self.view.ui.label_file_status1,
            self.view.ui.label_file_status2,
            self.view.ui.label_file_status3,
        ]

        # Clear all status messages
        for status_box in status_boxes:
            status_box.setText("")

        if not file_tree_node:
            return

        status_messages = utils.getAssetStatusMessages(file_tree_node)

        status_box_num = 0
        for status_category in reversed(sorted(status_messages.keys())):
            messages = status_messages[status_category]
            for status_color, status_message in messages:
                status_box = status_boxes[status_box_num]
                status_box.setText(status_message)
                logger.debug(f"Setting status message: {status_message}")
                if status_color == ui_constants.STATUS_INFO:
                    ui_utils.setProperty(status_box,"status_info")
                if status_color == ui_constants.STATUS_WARN:
                    ui_utils.setProperty(status_box,"status_warn")
                elif status_color == ui_constants.STATUS_ERROR:
                    ui_utils.setProperty(status_box,"status_error")
                elif status_color == ui_constants.STATUS_DISABLE:
                    ui_utils.setProperty(status_box,"status_disable")
                elif status_color == ui_constants.STATUS_SPECIAL:
                    ui_utils.setProperty(status_box,"status_special")

                status_box_num += 1
                if status_box_num > len(status_boxes):
                    break

    def cancel(self):
        """Close the view."""
        logger.debug("Closing Preflight UI")
        self.model.project.submission_adapter.gm_project.jobs = []
        self.view.close()

    def save(self):
        """Save the current user settings.

        This method saves the current user settings of the file tree to a settings file
        located in the same directory as the current Houdini project file.
        """
        settings_file = utils.getUserSettingsFilePath()
        self.file_tree_controller.model.file_tree.saveUserSettings(settings_file)
        self.model.project.saveUserSettings(settings_file)
        logger.debug(f"User settings saved to file: {settings_file}")

    def saveQuit(self):
        """Save the current user settings and close the view.

        This method saves the current user settings of the file tree to a settings file
        located in the same directory as the current Houdini project file, and then closes
        the current view, effectively canceling any ongoing operations and dismissing the user interface.
        """
        self.save()
        self.cancel()

    def submit(self):
        """Submit the current job to GridMarkets."""
        self.save()
        try:
            logger.debug("Submitting project to GridMarkets...")
            submission.submit(
                self.model.project,
                self.job_tree_controller.model.job_tree,
                self.file_tree_controller.model.file_tree,
            )
            ui_utils.displayMessage("Submission complete!", "GridMarkets", severity=hou.severityType.Message)
        except Exception as e:
            ui_utils.displayMessage("Submission Failed", details=e)
        self.cancel()

    def openHelp(self):
        """Open the Help Browser pane set to the submission node's help page."""
        with contextlib.suppress(Exception):
            desktop = hou.ui.curDesktop()
            browser = desktop.paneTabOfType(hou.paneTabType.HelpBrowser)
            if browser is None:
                 browser = desktop.createFloatingPaneTab(hou.paneTabType.HelpBrowser)

            browser.setUrl(ui_constants.HELP_URL)

    def openWarningsDialog(self):
        """Open the Warnings dialog."""
        self.warning_controller.show()

    def validateSelectedFramesText(self, mode):
        """Validates the text input for frame selection fields.

        This method ensures that the text input for frame selection fields (upload or download)
        contains only valid characters(digits, commas, hyphens, and 'x'). Any invalid
        characters are removed from the input.

        Args:
            mode(str): The mode of the frame selection, either "upload" or "download".

        Returns:
            None
        """
        re_compiled = constants.RE.stringFrameSpec

        control = None
        if mode == "upload":
            control = self.view.ui.select_frames_upload

        elif mode == "download":
            control = self.view.ui.select_frames_download

        newtext = re.sub(re_compiled, '', str(control.text()))

        cursor_pos = control.cursorPosition()
        control.setText(newtext)
        control.setCursorPosition(cursor_pos)

    def validateProjectFieldText(self, control="project"):
        """Validates the text input of a project field.

        This method sanitizes and updates the text of a specified project field in the view.
        It removes invalid characters, replaces spaces with underscores, and optionally strips
        leading and trailing whitespace.

        Args:
            control (str): The name of the project field to edit. Can be "project_name", "submission_label", or
            "submission_comment".
        """
        if control == "project_name":
            re_compiled= re.compile("[^a-zA-Z0-9,\-_ ]+")
            text = self.view.getProjectName()
            field = self.view.ui.project_name
            replace_spaces = True
            strip = False
        elif control == "submission_label":
            re_compiled= re.compile("[^a-zA-Z0-9_ ]+")
            text = self.view.getSubmissionLabel()
            field = self.view.ui.submission_label
            replace_spaces = True
            strip = False
        elif control == "submission_comment":
            re_compiled = None
            text = self.view.getSubmissionComment()
            field = self.view.ui.submission_comment
            replace_spaces = False
            strip = True
        else:
            return

        newtext = text

        if re_compiled:
            newtext = re.sub(re_compiled, '', text)

        if replace_spaces:
            newtext = newtext.replace(" ","_")

        if strip:
            newtext.strip()

        cursor_pos = field.cursorPosition()
        if control == "project_name":
            self.projectNameChanged(newtext)
        elif control == "submission_label":
            self.submissionLabelChanged(newtext)
        elif control == "submission_comment":
            self.submissionCommentChanged(newtext)
        field.setCursorPosition(cursor_pos)
