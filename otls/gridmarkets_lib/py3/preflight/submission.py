import copy
import pprint
from pathlib import Path

import hou

import constants
from gridmarkets import envoy_client
from preflight.utils import logger
from utility import func_library


class SubmissionAdapter:
    """Mocks the utility.project.project class implementing the 2 required submission methods."""

    def __init__(self, gm_project):
        """Initialize the SubmissionAdapter with a project.

        Args:
            gm_project (utility.project.project): The GridMarkets project object containing project information.
        """
        self.gm_project = gm_project
        self.serialize = copy.deepcopy(self.gm_project.serialize)
        self.upload_serialize = copy.deepcopy(self.gm_project.upload_serialize)


def injectPreflightJobs(submission, preflight_job_tree):
    """Inject preflight job details into the submission object.

    This function iterates over the preflight job tree and updates the corresponding
    job details in the submission object

    Args:
        submission (SubmissionAdapter): The submission adapter containing serialized project data.
        preflight_job_tree (JobTree): The preflight job tree containing job details to be injected.
    """
    submission_jobs = submission.serialize["project_request"]["jobs"]
    for preflight_job in preflight_job_tree.root.children:
        job = preflight_job.job_details_table.job
        for submission_job in submission_jobs:
            if submission_job["id"] == job.job_id:
                submission_job["instances"] = job.instances
                submission_job["machine_type"] = job.machine_type # This should be an empty string if is at the default
                submission_job["app_version"] = job.selected_version
                if submission_job.get("credits_budget"):
                    submission_job["credits_budget"]["value"] = job.credits_budget
                    submission_job["credits_budget"]["action"] = job.credits_budget_action
                break


def injectPreflightProject(submission, preflight_project):
    """Inject preflight project details into the submission object.

    Args:
        submission (SubmissionAdapter): The submission adapter containing serialized project data.
        preflight_project (PreflightProject): The preflight project containing project details to be injected.
    """
    submission.serialize["project_request"]["name"] = preflight_project.project_name
    submission.serialize["project_request"]["submission_name"] = preflight_project.submission_label
    submission.serialize["project_request"]["description"] = preflight_project.submission_comment
    submission.serialize["project_files"][0]["remoteRoot"] = f"/{preflight_project.project_name}"
    submission.upload_serialize["upload"][0]["remoteRoot"] = f"/{preflight_project.project_name}"


def injectPreflightFiles(submission, preflight_file_tree, upload_only):
    """Injects preflight file details into the submission object.

    This function processes the preflight file tree to determine which files need to be uploaded
    and downloaded, and updates the submission object accordingly.

    Args:
        submission (SubmissionAdapter): The submission adapter containing serialized project data.
        preflight_file_tree (FileTree): The preflight file tree containing file details to be injected.
        upload_only (bool): If True, the upload_serialize data is updated. Otherwise, the serialize
            data is updated.
    """
    nodes = preflight_file_tree.getLeafNodes()
    upload_files = set()
    download_files = set()
    for node in nodes:
        if node.upload and node.validateForbiddenLinuxPaths():
            for f in node.getUploadFiles():
                if f.exists:
                    upload_files.add(f.path)
        if node.download:
            download_files.add(node.path)
    upload_files = sorted(list(upload_files))
    download_files = sorted(list(download_files))

    if upload_only:
        submission.upload_serialize["upload"][0]["files"] = upload_files
        submission.serialize["project_files"][0]["files"] = []
    else:
        submission.serialize["project_files"][0]["files"] = upload_files

    # Clear the watch files and output upload
    submission.serialize["watch_files"] = {}
    submission.serialize["project_request"]["watch_files"] = {}
    submission.serialize["project_request"]["output_upload"] = []
    project_name = submission.serialize["project_request"]["name"]
    remote_root = f"/{project_name}"
    for f in download_files:
        # Add the download files to the watch files
        expanded_path = func_library.expandHoudiniVariables(f, constants.RE.perFrameSpec).pop()
        submission.serialize["watch_files"][expanded_path] = Path(f).parent.as_posix()
        submission.serialize["project_request"]["watch_files"][expanded_path] = Path(f).parent.as_posix()

        # Add the download files to the output upload
        output_pattern = remote_root + fr"/{Path(f).parent.as_posix()}/.+"
        submission.serialize["project_request"]["output_upload"].append(output_pattern)
        submission.serialize["project_request"]["output_upload"].append(output_pattern.replace("/", "\\\\"))


def submit(preflight_project, preflight_job_tree, preflight_file_tree):
    """Submits the project by injecting the preflight data into the submission adapter.

    Args:
        preflight_project (GridMarketsProjectSettings): The preflight project containing project details and submission adapter.
        preflight_job_tree (JobTree): The preflight job tree containing job details to be injected.
        preflight_file_tree (FileTree): The preflight file tree containing file details to be injected.
    """
    hou.hipFile.saveAndBackup()
    submission_adapter = preflight_project.submission_adapter
    injectPreflightJobs(submission_adapter, preflight_job_tree)
    injectPreflightProject(submission_adapter, preflight_project)

    envoy = envoy_client.EnvoyClient()
    if preflight_project.upload_files and not preflight_project.start_render_jobs:
        injectPreflightFiles(submission_adapter, preflight_file_tree, upload_only=True)
        logger.debug(f"Upload Project: \n{pprint.pformat(submission_adapter.upload_serialize)}")
        envoy.upload_project_files(submission_adapter)
    elif preflight_project.upload_files and preflight_project.start_render_jobs:
        injectPreflightFiles(submission_adapter, preflight_file_tree, upload_only=False)
        logger.debug(f"Submit Project: \n{pprint.pformat(submission_adapter.serialize)}")
        envoy.submit_project(submission_adapter, skip_upload=False)
    elif not preflight_project.upload_files and preflight_project.start_render_jobs:
        injectPreflightFiles(submission_adapter, preflight_file_tree, upload_only=True)
        logger.debug(f"Submit Project: \n{pprint.pformat(submission_adapter.serialize)}")
        envoy.submit_project(submission_adapter, skip_upload=True)
