import hou

from preflight.ui import icons as ui_icons
from preflight.ui import ui_constants
from preflight.ui import utils as ui_utils
from preflight.ui.qt import QtCore
from preflight.ui.qt import QtWidgets

semaphore_main_ui_lock = QtCore.QSemaphore(1)

class PreflightView(QtWidgets.QMainWindow):

    def __init__(self):
        parent = hou.qt.mainWindow() if hou.isUIAvailable() else None
        super().__init__(parent, QtCore.Qt.WindowType.WindowStaysOnTopHint)

        self.ui = ui_utils.loadUi("main", self)
        self._setup_ui()

    def _setup_ui(self):
        # Have to set CSS properties prior to setting the window's stylesheet
        # Main project labels
        self.ui.label_maintitle.setProperty("maintitle", True)
        self.ui.label_files.setProperty("subtitle", True)
        self.ui.label_file_details.setProperty("subtitle", True)
        self.ui.label_jobs.setProperty("subtitle", True)
        self.ui.label_job_details.setProperty("subtitle", True)

        # Bottom file status labels
        ui_utils.setProperty(self.ui.label_file_status1,"status_info")
        ui_utils.setProperty(self.ui.label_file_status2,"status_info")
        ui_utils.setProperty(self.ui.label_file_status3,"status_info")

        # Cached Preflight label (No longer used)
        self.ui.label_cached_preflight.setVisible(False)
        self.ui.tog_allow_cached_submit.setVisible(False)

        # Warnings
        self.ui.but_warnings.setVisible(True)
        self.ui.but_warnings.setIcon(ui_icons.getActionIcon("warning"))

        # Debug
        self.ui.but_debug.setVisible(False)
        self.ui.but_debug.setVisible(bool(hou.getenv("GM_DEBUG")))

        # Refresh (not used)
        self.ui.but_refresh.setEnabled(False)

        # Additional Files Menu
        self.add_additional_files_menu = QtWidgets.QMenu()
        self.add_additional_files_action = self.add_additional_files_menu.addAction("Add files")
        self.add_additional_dirs_action = self.add_additional_files_menu.addAction("Add directories")
        self.ui.but_file_add.setMenu(self.add_additional_files_menu)
        ui_utils.setCSS(self.add_additional_files_menu)

        # Upload All Frames (Not used)
        self.ui.tog_upload_all_frames.setChecked(False)
        self.ui.tog_upload_all_frames.setVisible(False)

        self.disableFileDetails()

        # File Views
        self.ui.tree_files_local.setIconSize(ui_constants.ICON_SIZE)
        self.ui.table_file_details.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        self.ui.table_file_parms.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        self.ui.frame_pattern_controls.setVisible(False)
        self.ui.frame_dir_controls.setVisible(False)
        self.ui.splitter_files.setSizes([450, 125, 225])
        self.ui.splitter_file_details.setSizes([65, 35])

        # Jobs Views
        self.ui.splitter_jobs.setSizes([1, 300])
        self.ui.tree_jobs.setIconSize(ui_constants.ICON_SIZE)
        self.ui.table_jobs_details.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)
        self.ui.table_jobs_details.horizontalHeader().setVisible(True)

        # Env Vars Views
        self.ui.table_dir_env.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft)

        # Dir Scan Defaults (Not used)
        self.ui.table_dir_scan_defaults.setVisible(False)

        # Help Button
        self.ui.but_help.setIcon(ui_icons.getActionIcon("help"))

        ui_utils.center(self)
        ui_utils.setCSS(self)

    def closeEvent(self, *args, **kwargs):
        """Handle the close event for the main window.

        Releases the semaphore lock and then calls the parent class's
        closeEvent method to ensure proper closing of the window.
        """
        semaphore_main_ui_lock.release()
        super().closeEvent(*args, **kwargs)

    ########## File Details Upload Frames ##########

    def setUploadFrames(self, text):
        """Set the File Details Upload Frames text.

        Args:
            text (str): The upload frames specifier in string form. Example: 1,5-10
            """
        self.ui.select_frames_upload.setText(text)

    def disableUploadFramesLabel(self):
        """Disable the File Details Upload Frames label."""
        self.ui.label_frames_upload.setEnabled(False)

    def disableUploadFrames(self):
        """Disable the File Details Upload Frames input field, clear the placeholder text, and reset the text."""
        self.ui.select_frames_upload.setEnabled(False)
        self.ui.select_frames_upload.setPlaceholderText("")
        self.setUploadFrames("")

    def enableUploadFramesLabel(self):
        """Enable the File Details Upload Frames label."""
        self.ui.label_frames_upload.setEnabled(True)

    def enableUploadFrames(self, text=None, placeholder=None):
        """Enable the File Details Upload Frames input field, set the placeholder text, and optionally set the content.

        Args:
            text (str): The upload frames specifier in string form. Example: 1,5-10
            placeholder (str): The placeholder text.
        """
        self.ui.select_frames_upload.setEnabled(True)
        self.ui.select_frames_upload.setPlaceholderText(placeholder)
        if text is not None:
            self.setUploadFrames(text)

    ########## File Details Download Frames ##########

    def setDownloadFrames(self, text):
        """Set the File Details Download Frames text.

        Args:
            text (str): The download frames specifier in string form. Example: 1,5-10
        """
        self.ui.select_frames_download.setText(text)

    def disableDownloadFramesLabel(self):
        """Disable the File Details Download Frames label."""
        self.ui.label_frames_download.setEnabled(False)

    def disableDownloadFrames(self):
        """Disable the File Details Download Frames input field, clear the placeholder text, and reset the text."""
        self.ui.select_frames_download.setEnabled(False)
        self.ui.select_frames_download.setPlaceholderText("")
        self.setDownloadFrames("")

    def enableDownloadFramesLabel(self):
        """Enable the File Details Download Frames label."""
        self.ui.label_frames_download.setEnabled(True)

    def enableDownloadFrames(self, text=None):
        """Enable the File Details Download Frames input field, set the placeholder text, and optionally set the content.

        Args:
            text (str): The download frames specifier in string form. Example: 1,5-10
        """
        self.ui.select_frames_download.setEnabled(True)
        self.ui.select_frames_download.setPlaceholderText(ui_constants.DOWNLOAD_FRAMES_PLACEHOLDER_TEXT)
        if text is not None:
            self.setDownloadFrames(text)

    ########## File Details Number of Files ##########

    def setNumberOfFiles(self, num_files):
        """Set the File Details Number of Files amount.

        Args:
            num_files (int, str): The number of files.
        """
        self.ui.disp_numfiles.setText(str(num_files))

    def disableNumberOfFiles(self):
        """Disable the File Details Number of Files display and clear the input field."""
        self.ui.label_numfiles.setEnabled(False)
        self.ui.disp_numfiles.setEnabled(False)
        self.setNumberOfFiles("")

    def enableNumberOfFiles(self, num_files):
        """Enable the File Details Number of Files display and set the input field.

        Args:
            num_files (int): The number of files.
        """
        self.ui.disp_numfiles.setEnabled(True)
        self.ui.label_numfiles.setEnabled(True)
        self.setNumberOfFiles(num_files)

    ########## File Details File Size ##########

    def setFileSize(self, size):
        """Set the File Details File Size.

        Args:
            size (str): The file size formatted as a string.
        """
        self.ui.disp_size.setText(size)

    def disableFileSize(self):
        """Disable the File Details File Size display and clear the input field."""
        self.ui.label_size.setEnabled(False)
        self.ui.disp_size.setEnabled(False)
        self.setFileSize("")

    def enableFileSize(self, size):
        """Enable the File Details File Size display and set the input field.

        Args:
            size (str): The file size formatted as a string.
        """
        self.ui.disp_size.setEnabled(True)
        self.ui.label_size.setEnabled(True)
        self.setFileSize(size)

    ########## File Details ##########

    def disableFileDetails(self):
        """Disable all File Details sections."""
        self.disableUploadFramesLabel()
        self.disableUploadFrames()
        self.disableDownloadFramesLabel()
        self.disableDownloadFrames()
        self.disableNumberOfFiles()
        self.disableFileSize()

    ########## Remove Additional File ##########

    def disableRemoveButton(self):
        """Disable the Remove Additional File Button."""
        self.ui.but_file_remove.setEnabled(False)

    def enableRemoveButton(self):
        """Enable the Remove Additional File Button."""
        self.ui.but_file_remove.setEnabled(True)

    ########## Total Upload Files ##########

    def setTotalUploadFilesNumber(self, num_files):
        """Set the Total Upload Files number.

        Args:
            num_files (int): The total number of files to upload.
        """
        self.ui.disp_numfiles_total.setText(str(num_files))

    ########## Total Upload Size ##########

    def setTotalUploadFilesSize(self, size):
        """Set the Total Upload Size.

        Args:
            size (str): The total size of the files to upload formatted as a string.
        """
        self.ui.disp_size_total.setText(size)

    ########## Total Jobs ##########

    def setTotalJobs(self, num_jobs):
        """Set the Total Jobs number.

        Args:
            num_jobs (int): The total number of jobs.
        """
        self.ui.disp_numjobs_total.setText(str(num_jobs))

    ########## Upload Files Checkbox ##########

    def setUploadFilesStatus(self, status):
        """Set the value of the Upload Files checkbox."""
        self.ui.tog_upload_files.setChecked(status)

    ########## Start Render Jobs Checkbox ##########

    def setStartRenderJobsStatus(self, status):
        """Set the value of the Start Render Jobs checkbox."""
        self.ui.tog_create_jobs.setChecked(status)

    ########## Save and Continue ##########

    def disableSubmitButton(self):
        """Disable the Save and Continue button."""
        self.ui.but_okay.setEnabled(False)

    def enableSubmitButton(self):
        """Enable the Save and Continue button."""
        self.ui.but_okay.setEnabled(True)

    ########## View Warnings ##########

    def showWarningsButton(self):
        """Show the View Warnings button."""
        self.ui.but_warnings.setVisible(True)

    def hideWarningsButton(self):
        """Hide the View Warnings button."""
        self.ui.but_warnings.setVisible(False)

    ########## Project Name ##########

    def setProjectName(self, name):
        """Set the Project Name.

        Args:
            name (str): The project name.
        """
        self.ui.project_name.setText(name)

    def getProjectName(self):
        """Get the Project Name.

        Returns:
            str: The project name.
        """
        return self.ui.project_name.text()

    def setProjectNamePlaceholder(self, text):
        """Set the Project Name placeholder text.

        Args:
            text (str): The placeholder text.
        """
        self.ui.project_name.setPlaceholderText(text)

    ########## Submission Label ##########

    def setSubmissionLabel(self, label):
        """Set the Submission Label.

        Args:
            label (str): The submission label.
        """
        self.ui.submission_label.setText(label)

    def getSubmissionLabel(self):
        """Get the Submission Label.

        Returns:
            str: The submission label.
        """
        return self.ui.submission_label.text()

    def setSubmissionLabelPlaceholder(self, text):
        """Set the Submission Label placeholder text.

        Args:
            text (str): The placeholder text.
        """
        self.ui.submission_label.setPlaceholderText(text)

    ########## Submission Comment ##########

    def setSubmissionComment(self, comment):
        """Set the Submission Comment.

        Args:
            comment (str): The submission comment.
        """
        self.ui.submission_comment.setText(comment)

    def getSubmissionComment(self):
        """Get the Submission Comment.

        Returns:
            str: The submission comment.
        """
        return self.ui.submission_comment.text()

    ########## Status1 Info ##########

    def setStatus1Info(self, text):
        """Set the Status1 Info text.

        Args:
            text (str): The Status1 Info text.
        """
        self.ui.label_file_status1.setText(text)

    ########## Status2 Info ##########

    def setStatus2Info(self, text):
        """Set the Status2 Info text.

        Args:
            text (str): The Status2 Info text.
        """
        self.ui.label_file_status2.setText(text)

    ########## Status3 Info ##########

    def setStatus3Info(self, text):
        """Set the Status3 Info text.

        Args:
            text (str): The Status3 Info text.
        """
        self.ui.label_file_status3.setText(text)

    ########## Debug Button ##########

    def showDebugButton(self):
        """Show the Debug button."""
        self.ui.but_debug.setVisible(True)

    def hideDebugButton(self):
        """Hide the Debug button."""
        self.ui.but_debug.setVisible(False)
