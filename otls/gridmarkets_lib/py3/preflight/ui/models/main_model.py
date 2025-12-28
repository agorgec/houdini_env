from preflight.ui.qt import QtCore


class PreflightProjectModel(QtCore.QObject):
    """A model class for managing preflight project settings.

    This class handles the project name, submission label, submission comment, and submission node.
    It provides properties for these attributes and emits signals when they are changed.
    """
    project_name_changed = QtCore.Signal(str)
    submission_label_changed = QtCore.Signal(str)
    submission_comment_changed = QtCore.Signal(str)
    upload_files_changed = QtCore.Signal(bool)
    start_render_jobs_changed = QtCore.Signal(bool)

    def __init__(self, project):
        """Initialize the PreflightProjectModel instance.

        Args:
            project (preflight.models.project.GridMarketsProjectSettings): The GridMarketProject instance.
        """
        super().__init__()
        self.project = project

    @property
    def project_name(self):
        """Get the project name.

        Returns:
            str: The name of the project.
        """
        return self.project.project_name

    @property
    def default_project_name(self):
        """Get the default project name.

        Returns:
            str: The default name of the project.
        """
        return self.project.default_project_name

    @property
    def submission_label(self):
        """Get the submission label.

        Returns:
            str: The label for the submission.
        """
        return self.project.submission_label

    @property
    def default_submission_label(self):
        """Get the default submission label.

        Returns:
            str: The default label for the submission.
        """
        return self.project.default_submission_label

    @property
    def submission_comment(self):
        """Get the submission comment.

        Returns:
            str: The comment for the submission.
        """
        return self.project.submission_comment

    @property
    def upload_files(self):
        """Get the upload files flag.

        Returns:
            bool: True if files should be uploaded, False otherwise.
        """
        return self.project.upload_files

    @property
    def start_render_jobs(self):
        """Get the start render jobs flag.

        Returns:
            bool: True if render jobs should be started, False otherwise.
        """
        return self.project.start_render_jobs

    @project_name.setter
    def project_name(self, value):
        """Set the project name and emit the project_name_changed signal.

        Args:
            value (str): The new project name to set.
        """
        self.project.project_name = value
        self.project_name_changed.emit(value)

    @submission_label.setter
    def submission_label(self, value):
        """Set the submission label and emit the submission_label_changed signal.

        Args:
            value (str): The new submission label to set.
        """
        self.project.submission_label = value
        self.submission_label_changed.emit(value)

    @submission_comment.setter
    def submission_comment(self, value):
        """Set the submission comment and emit the submission_comment_changed signal.

        Args:
            value (str): The new submission comment to set.
        """
        self.project.submission_comment = value
        self.submission_comment_changed.emit(value)

    @upload_files.setter
    def upload_files(self, value):
        """Set the upload files flag and emit the upload_files_changed signal.

        Args:
            value (bool): True if files should be uploaded, False otherwise.
        """
        self.project.upload_files = value
        self.upload_files_changed.emit(value)

    @start_render_jobs.setter
    def start_render_jobs(self, value):
        """Set the start render jobs flag and emit the start_render_jobs_changed signal.

        Args:
            value (bool): True if render jobs should be started, False otherwise.
        """
        self.project.start_render_jobs = value
        self.start_render_jobs_changed.emit(value)
