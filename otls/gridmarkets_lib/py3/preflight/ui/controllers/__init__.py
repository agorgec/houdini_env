from enum import Enum

class ControllerType(Enum):
    FILE_TREE = "file_tree"
    FILE_PARM = "file_parm"
    FILE_DETAILS = "file_details"
    ENV_VARS = "env_vars"
    JOBS_TREE = "jobs_tree"
    JOBS_DETAILS = "jobs_details"