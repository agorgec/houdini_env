from preflight import utils
from preflight.adapters import gmProjectToPreflightEnvVars
from preflight.adapters import gmProjectToPreflightFileTree
from preflight.adapters import gmProjectToPreflightJobTree
from preflight.adapters import gmProjectToPreflightProjectSettings
from preflight.adapters import initializeJobs
from preflight.models.file_tree import injectEnvVarsSuffixToNodes
from preflight.submission import SubmissionAdapter
from preflight.ui.controllers import ControllerType
from preflight.ui.controllers import env_vars_controller
from preflight.ui.controllers import jobs_controller
from preflight.ui.controllers import main_controller
from preflight.ui.controllers import scene_files_controller
from preflight.ui.models import env_vars_model
from preflight.ui.models import jobs_model
from preflight.ui.models import main_model
from preflight.ui.models import scene_files_model
from preflight.ui.views import main_view
from preflight.utils import logger


preflight_controller = None
semaphore_main_ui_lock = main_view.semaphore_main_ui_lock


def _start_file_tree_widget(ui_view, file_tree):
    """Initialize the file tree widget.

    Args:
        ui_view (PreflightView): The main UI view object.
        file_tree (FileTree): The file tree object containing file information.

    Returns:
        FileTreeController: The controller for the file tree widget.
    """
    file_tree_model = scene_files_model.FileTreeModel(file_tree)
    file_tree_local_view = ui_view.ui.tree_files_local
    file_tree_remote_view = ui_view.ui.tree_files_remote
    file_tree_controller = scene_files_controller.FileTreeController(file_tree_local_view, file_tree_remote_view, file_tree_model)
    return file_tree_controller


def _start_file_parms_widget(ui_view):
    """Initialize the file parameters widget.

    Args:
        ui_view (PreflightView): The main UI view object.

    Returns:
        FileParmController: The controller for the file parameters widget.
    """
    file_parm_model = scene_files_model.FileParmModel()
    file_parm_view = ui_view.ui.table_file_parms
    file_parm_controller = scene_files_controller.FileParmController(file_parm_view, file_parm_model)
    return file_parm_controller


def _start_file_details_widget(ui_view):
    """Initialize the file details widget.

    Args:
        ui_view (PreflightView): The main UI view object.

    Returns:
        FileDetailsController: The controller for the file details widget.
    """
    file_details_model = scene_files_model.FileDetailsModel()
    file_details_view = ui_view.ui.table_file_details
    file_details_controller = scene_files_controller.FileDetailsController(file_details_view, file_details_model)
    return file_details_controller


def _start_job_tree_widget(ui_view, job_tree):
    """Initialize the job tree widget.

    Args:
        ui_view (PreflightView): The main UI view object.
        job_tree (JobTree): The job tree object containing job information.

    Returns:
        JobTreeController: The controller for the job tree widget.
    """
    jobs_tree_model = jobs_model.JobTreeModel(job_tree)
    jobs_tree_view = ui_view.ui.tree_jobs
    jobs_tree_controller = jobs_controller.JobTreeController(jobs_tree_view, jobs_tree_model)
    return jobs_tree_controller


def _start_job_details_widget(ui_view):
    """Initialize the job details widget.

    Args:
        ui_view (PreflightView): The main UI view object.

    Returns:
        JobDetailsController: The controller for the job details widget.
    """
    jobs_details_model = jobs_model.JobDetailsModel()
    jobs_details_view = ui_view.ui.table_jobs_details
    jobs_details_controller = jobs_controller.JobDetailsController(jobs_details_view, jobs_details_model)
    return jobs_details_controller


def _start_env_vars_widget(ui_view, gm_env_vars):
    """Initialize the environment variables widget.

    Args:
        ui_view (PreflightView): The main UI view object.
        gm_env_vars (preflight.model.env_vars.GridMarketsEnvVars): The GridMarkets environment variables.

    Returns:
        EnvironmentVariablesController: The controller for the environment variables widget.
    """
    env_model = env_vars_model.EnvironmentVariablesModel(gm_env_vars)
    env_view = ui_view.ui.table_dir_env
    env_controller = env_vars_controller.EnvironmentVariablesController(env_view, env_model)
    return env_controller


def start_preflight_ui(file_tree, job_tree, gm_env_vars, project_settings):
    """
    Initialize and start the Preflight UI.

    This function sets up the main Preflight UI view and its sub-controllers for managing
    file trees, job trees, environment variables, and project settings. It then displays
    the UI to the user.

    Args:
        file_tree (FileTree): The file tree object containing file information.
        job_tree (JobTree): The job tree object containing job information.
        gm_env_vars (GridMarketsEnvVars): The GridMarkets environment variables.
        project_settings (ProjectSettings): The project settings object.
    """
    global preflight_controller

    # Create the main UI view
    preflight_ui_view = main_view.PreflightView()

    sub_controllers = {}

    # Files
    file_tree_controller = _start_file_tree_widget(preflight_ui_view, file_tree)
    sub_controllers[ControllerType.FILE_TREE] = file_tree_controller

    file_parm_controller = _start_file_parms_widget(preflight_ui_view)
    sub_controllers[ControllerType.FILE_PARM] = file_parm_controller

    file_details_controller = _start_file_details_widget(preflight_ui_view)
    sub_controllers[ControllerType.FILE_DETAILS] = file_details_controller

    # Environment Variables
    env_controller = _start_env_vars_widget(preflight_ui_view, gm_env_vars)
    sub_controllers[ControllerType.ENV_VARS] = env_controller

    # Jobs
    jobs_tree_controller = _start_job_tree_widget(preflight_ui_view, job_tree)
    sub_controllers[ControllerType.JOBS_TREE] = jobs_tree_controller

    jobs_details_controller = _start_job_details_widget(preflight_ui_view)
    sub_controllers[ControllerType.JOBS_DETAILS] = jobs_details_controller

    # Main preflight model
    preflight_model = main_model.PreflightProjectModel(project_settings)
    preflight_controller = main_controller.PreflightMainController(preflight_ui_view, preflight_model, sub_controllers)

    # Show the UI
    preflight_controller.show()


def preflight(file_tree, job_tree, gm_env_vars, project_settings):
    """Perform the preflight process.

    This function loads user settings for the file tree and project, injects environment variables
    into the file tree, and starts the Preflight UI.

    Args:
        file_tree (FileTree): The file tree object containing file information.
        job_tree (JobTree): The job tree object containing job information.
        gm_env_vars (GridMarketsEnvVars): The GridMarkets environment variables.
        project_settings (ProjectSettings): The project settings object.
    """
    if semaphore_main_ui_lock.tryAcquire():
        # Load User Settings for file tree and project
        settings_file = utils.getUserSettingsFilePath()
        logger.debug(f"Loading user settings from file: {settings_file}")
        file_tree.loadUserSettingsFromFile(settings_file)
        project_settings.loadUserSettingsFromFile(settings_file)

        # Inject environment variables to file tree
        injectEnvVarsSuffixToNodes(file_tree, gm_env_vars)

        # Start the UI
        start_preflight_ui(file_tree, job_tree, gm_env_vars, project_settings)


def preflightFromGmProject(gm_project):
    """Convert a GridMarkets project to preflight data structures and start the preflight process.

    Args:
        gm_project (utility.project.project): The project object.
    """
    initializeJobs(gm_project)
    project_settings = gmProjectToPreflightProjectSettings(gm_project)
    job_tree = gmProjectToPreflightJobTree(gm_project)
    gm_env_vars = gmProjectToPreflightEnvVars(gm_project)
    file_tree = gmProjectToPreflightFileTree(gm_project, job_tree)
    project_settings.submission_adapter = SubmissionAdapter(gm_project)
    preflight(file_tree, job_tree, gm_env_vars, project_settings)
