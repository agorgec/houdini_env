import contextlib

import hou

from preflight import utils


class GridMarketsProjectSettings:
    """Represents project settings in GridMarkets."""

    def __init__(
            self,
            project_name=None,
            submission_label=None,
            submission_comment=None,
            submission_node=None,
            default_project_name=None,
            default_submission_label=None,
            upload_files=True,
            start_render_jobs=True,
            submission_adapter=None,
            warnings=None,
        ):
        """Initialize the GridMarketsProjectSettings instance.

        Args:
            project_name (str, optional): The name of the project. Defaults to None.
            submission_label (str, optional): The label for the submission. Defaults to None.
            submission_comment (str, optional): The comment for the submission. Defaults to None.
            submission_node (str, optional): The node for the submission. Defaults to None.
            default_project_name (str, optional): The default name of the project. Defaults to None.
            default_submission_label (str, optional): The default label for the submission. Defaults to None.
            upload_files (bool, optional): Upload files as specified. If False it will upload zero files and run the
                jobs with the existing remote files. It won't even upload the hip file. This can be useful to rerun
                specific frames with existing files. If True it uploads all files.
            start_render_jobs (bool, optional): Start the render jobs after submission.
            submission_adapter (preflight.submission.SubmissionAdapter, optional): The submission adapter to use.
            warnings (list[utility.Warning], optional): A list of warnings. Defaults to None.
        """
        self.project_name = project_name
        self.submission_label = submission_label
        self.submission_comment = submission_comment
        self.submission_node = submission_node
        self.default_project_name = default_project_name
        self.default_submission_label = default_submission_label
        self.upload_files = upload_files
        self.start_render_jobs = start_render_jobs
        self.submission_adapter = submission_adapter
        self.warnings = warnings

    def dumpUserSettings(self):
        """Dump the project settings into a dictionary.

        Returns:
            dict: A dictionary containing the project settings.
        """
        settings = {
            "project_name": self.project_name,
            "submission_label": self.submission_label,
            "submission_comment": self.submission_comment,
            "submission_node": self.submission_node.path() if self.submission_node else None,
            "upload_files": self.upload_files,
            "start_render_jobs": self.start_render_jobs,
        }
        return settings

    def saveUserSettings(self, output_file):
        """Save the project settings to a json file.

        Args:
            output_file (Path, str): The path to the output file.
        """
        utils.saveConfig(type(self).__name__, self.dumpUserSettings(), output_file)

    def loadUserSettingsFromFile(self, input_file):
        """Load the project settings from a json file.

        Args:
            input_file (Path, str): The path to the input file.
        """
        settings = utils.loadConfig(type(self).__name__, input_file)
        if not settings:
            return
        self.loadUserSettings(settings)

    def loadUserSettings(self, settings):
        """Load the project user settings from a dictionary.

        Args:
            settings (dict): A dictionary containing the project user settings.
        """
        self.project_name = settings.get("project_name", self.project_name)
        self.submission_label = settings.get("submission_label", self.submission_label)
        self.submission_comment = settings.get("submission_comment", self.submission_comment)
        with contextlib.suppress(hou.OperationFailed):
            self.submission_node = hou.node(settings.get("submission_node", None))
        self.upload_files = settings.get("upload_files", self.upload_files)
        self.start_render_jobs = settings.get("start_render_jobs", self.start_render_jobs)

    def __repr__(self):
        return (f"GridMarketsProjectSettings(project_name={self.project_name!r}, submission_label={self.submission_label!r})"
                f", submission_comment={self.submission_comment!r}, submission_node={self.submission_node!r}"
                f", upload_files={self.upload_files!r}, start_render_jobs={self.start_render_jobs!r})")
