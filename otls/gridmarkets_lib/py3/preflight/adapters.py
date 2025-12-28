from pathlib import Path

import hou

from preflight import utils
from preflight.models.env_vars import GridMarketsEnvVars
from preflight.models.file_dependencies import GridMarketsAsset
from preflight.models.file_tree import FileTree
from preflight.models.job_dependencies import GridMarketsJob
from preflight.models.job_tree import JobTree
from preflight.models.project import GridMarketsProjectSettings
from preflight.utils import logger


def initializeJobs(gm_project):
    """Initializes the job definition for all jobs in the GridMarkets project.

    Args:
        gm_project (utility.project.project): The GridMarkets project to process.
    """
    for job in gm_project.jobs:
        job.jobDefinition()
        job.source_node.parseFileTree()
        job.setWatchFiles(gm_project)


def gmProjectToPreflightFileTree(gm_project, preflight_job_tree=None):
    """Translates a GridMarkets project to a preflight file tree.

    Args:
        gm_project (utility.project.project): The GridMarkets project to process.
        preflight_job_tree (JobTree, optional): The job tree containing job information.

    Returns:
        FileTree: The merged file tree containing all extracted assets.
    """

    def extractAssetsFromFileTree(file_tree, path="", assets_by_hash=None, frame_spec=None):
        """Recursively traverses a nested dict file tree to extract assets.

        Args:
            file_tree (dict): The nested dict file tree structure from the gm_project to traverse.
            path (str, optional): The current path within the file tree. Defaults to an empty string.
            assets_by_hash (dict, optional): A dictionary to store assets by their hash values. Defaults to None.
            frame_spec (str, optional): The default frame spec to use for the job. Defaults to None.

        Returns:
            list: A list of GridMarketsAsset objects extracted from the file tree.
        """
        if assets_by_hash is None:
            assets_by_hash = {}

        if isinstance(file_tree, dict):
            for key, value in file_tree.items():
                new_path = f"{path}/{key}" if path else key
                if key == "files" and isinstance(value, set):
                    # For USD files there may be a 'parms' key that contains a set of parm paths
                    if file_tree.get("parms"):
                        parm_paths = list(file_tree["parms"])
                        parms = []
                        for parm_path in parm_paths:
                            # Check if a valid Houdini parm can be called
                            try:
                                parm = hou.parm(parm_path)
                            except Exception:
                                continue
                            # If the parm exists, create a list out of it
                            if parm:
                                parms.append(parm)
                        parm_list = parms if parms else None
                    # For other files, the path is derived from the hierarchy of the tree, and there is just 1 parm
                    else:
                        # Extract the parm path
                        parm_path = "/" + "/".join(new_path.split("/")[:-1]).replace("scene", "", 1).lstrip("/")
                        # Check if a valid Houdini parm can be called
                        try:
                            parm = hou.parm(parm_path)
                        except Exception:
                            parm = None
                        # If the parm exists, create a list out of it
                        parm_list = [parm] if parm else None

                    files = sorted(value)
                    files = [utils.normalizePath(f).as_posix() for f in files]  # Convert to posix path to get consistent paths (This avoids "//" vs "/" issues)
                    pattern = file_tree.get("pattern", None)
                    xload = file_tree.get("xload")
                    if isinstance(xload, set):
                        xload = list(xload)[0]
                    upload, download = utils.decodexLoad(xload)

                    # Is a sequence:
                    if pattern:
                        if isinstance(pattern, set):
                            pattern = list(pattern)[0]
                        name = Path(pattern).name
                        asset = GridMarketsAsset(file_paths=files,
                                                 name=name,
                                                 ref_parms=parm_list,
                                                 upload=upload,
                                                 download=download,
                                                 default_frame_spec=frame_spec)
                        if asset.hash in assets_by_hash.keys():
                            if parm_list:
                                assets_by_hash[asset.hash].ref_parms.extend(parm_list)
                        else:
                            assets_by_hash[asset.hash] = asset

                    # List of single files
                    else:
                        for f in files:
                            name = Path(f).name
                            asset = GridMarketsAsset(file_paths=[f],
                                                     name=name,
                                                     ref_parms=parm_list,
                                                     upload=upload,
                                                     download=download,
                                                     default_frame_spec=frame_spec)
                            if asset.hash in assets_by_hash.keys():
                                asset_extracted = assets_by_hash[asset.hash]
                                if parm_list and asset_extracted.ref_parms:
                                    assets_by_hash[asset.hash].ref_parms.extend(parm_list)
                                elif parm_list:
                                    assets_by_hash[asset.hash].ref_parms = parm_list
                            else:
                                assets_by_hash[asset.hash] = asset

                else:
                    extractAssetsFromFileTree(value, new_path, assets_by_hash, frame_spec)
        return list(assets_by_hash.values())


    def extractAssetsFromFileSet(file_set, existing_asset_files=None, frame_spec=None):
        """Iterates over a set of file paths and creates assets for each file that isn't already in the existing assets.

        Args:
            file_set (set): A set of file paths to process.
            existing_asset_files (set, optional): A set of file paths that have already been processed. Defaults to None.
            frame_spec (str, optional): The default frame spec to use for the job. Defaults to None.

        Returns:
            list: A list of GridMarketsAsset objects created from the file set.
        """
        if existing_asset_files is None:
            existing_asset_files = set()
        assets = []
        for file_path in file_set:
            if file_path not in existing_asset_files:
                asset = GridMarketsAsset(file_paths=[utils.normalizePath(file_path).as_posix()],  # Convert to posix path to get consistent paths (This avoids "//" vs "/" issues)
                                         name=Path(file_path).name,
                                         upload=True,
                                         download=False,
                                         default_frame_spec=frame_spec)
                existing_asset_files.append(file_path)
                assets.append(asset)
        return assets


    def extractAssetsFromWatchFiles(watch_files, frame_spec=None):
        """Iterates over a list of watch files and creates GridMarketsAsset for each file.

        Args:
            watch_files (list): A list of watch file objects to process.
            frame_spec (str, optional): The default frame spec to use for the job. Defaults to None.

        Returns:
            list: A list of GridMarketsAsset objects created from the watch files.
        """
        assets = []
        for watch_file in watch_files:
            files = [utils.normalizePath(watch_file.output_pattern).as_posix()]  # Convert to posix path to get consistent paths (This avoids "//" vs "/" issues)
            name = Path(files[0]).name
            asset = GridMarketsAsset(file_paths=files,
                                     name=name,
                                     ref_parms=[watch_file.parm],
                                     upload=False,
                                     download=True,
                                     default_frame_spec=frame_spec)
            assets.append(asset)
        return assets


    trees = []
    for job in gm_project.jobs:
        default_frame_spec = utils.jobFrameSpecToFileFrameSpec(job.frames)

        # Get the matching preflight job
        preflight_job = None
        for preflight_job_node in preflight_job_tree.root.children:
            if job.job_definition.id == preflight_job_node.job_details_table.job.job_id:
                preflight_job = preflight_job_node.job_details_table.job
                break

        # Get the files from the job file tree
        upload_file_tree_assets = extractAssetsFromFileTree(job.file_tree, frame_spec=default_frame_spec)
        logger.debug(f"Extracted File Tree Assets: {upload_file_tree_assets}")

        # Get the files from job file set
        file_tree_files = []
        for _asset in upload_file_tree_assets:
            file_tree_files.extend(_asset.source_file_paths)
        upload_file_set_assets = extractAssetsFromFileSet(job.file_set, file_tree_files, frame_spec=default_frame_spec)
        logger.debug(f"Extracted File Set Assets: {upload_file_set_assets}")

        # Get the files from the watch files
        download_assets = extractAssetsFromWatchFiles(job.watch_files, frame_spec=default_frame_spec)
        logger.debug(f"Extracted Watch File Assets: {download_assets}")

        # Get the scene file
        scene_file = [GridMarketsAsset(file_paths=[hou.hipFile.path()], name=Path(hou.hipFile.path()).name, upload=True, download=False, default_frame_spec=default_frame_spec)]
        logger.debug(f"Extracted Scene File Asset: {scene_file}")

        _file_tree = FileTree(upload_file_tree_assets + upload_file_set_assets + download_assets + scene_file)
        if preflight_job:
            _file_tree.setAttributeOnAllNodes("jobs", [preflight_job])
        trees.append(_file_tree)

    if not trees:
        raise ValueError("No files were found in the project to generate the UI file tree.")

    # Merge the trees
    merged_tree = trees[0]
    for tree in trees[1:]:
        merged_tree.mergeWith(tree)
    return merged_tree


def gmProjectToPreflightJobTree(gm_project):
    """Translates a GridMarkets project to a preflight job tree.

    Args:
        gm_project (utility.project.project): The GridMarkets project to process.

    Returns:
        JobTree: The job tree containing all extracted job information.
    """
    gm_jobs = []
    for job in gm_project.jobs:
        download_outputs = []
        for watch_file in job.watch_files:
            download_outputs = [utils.normalizePath(watch_file.output_pattern).as_posix()] # Convert to posix path to get consistent paths (This avoids "//" vs "/" issues)

        gm_job = GridMarketsJob(
            job_id=job.job_definition.id,
            node=job.source_node.node,
            name=job.name,
            frames=job.frames,
            app_version=job.environ.houdini_version,
            app=job.app,
            take=getattr(job, "take", "None"),
            dependencies=getattr(job, "dependencies", []),
            plugins=getattr(job.job_definition, "plugins", {}),
            output_path=download_outputs,
            simulation=getattr(job, "simulation", False),
            sim_preview=getattr(job, "sim_preview", False),
            download_output=str(any(download_outputs)),
            use_gpu=job.source_node.rendergpu,
            instances=getattr(job, "instances", 1),
            machine_type=job.machine_type,
            credits_budget=getattr(job, "credits_budget_value", 0),
            credits_budget_action=getattr(job, "credits_budget_action", "alert"),
        )
        gm_jobs.append(gm_job)
    logger.debug(f"Extracted Jobs: {gm_jobs}")
    return JobTree(gm_jobs)


def gmProjectToPreflightEnvVars(gm_project):
    """Translates a GridMarkets project to preflight environment variables.

    Args:
        gm_project (utility.project.project): The GridMarkets project to process.

    Returns:
        GridMarketsEnvVars: The environment variables for the preflight process.
    """
    env_vars = {}
    for job in gm_project.jobs:
        if getattr(job, "project_env", None):
            for key in job.project_env.keys():
                value = job.project_env[key]["value"]
                if value:
                    if isinstance(value, str):
                        env_vars[key] = value
    gm_env_vars = GridMarketsEnvVars(env_vars)
    logger.debug(f"Extracted Environment Variables: {gm_env_vars}")
    return gm_env_vars


def gmProjectToPreflightProjectSettings(gm_project):
    """Translates a GridMarkets project to preflight project settings.

    Args:
        gm_project (utility.project.project): The GridMarkets project to process.

    Returns:
        GridMarketsProjectSettings: The project settings for the preflight process.
    """
    def extractWarnings(gm_project):
        """Extracts warnings from the GridMarkets project.

        Args:
            gm_project (utility.project.project): The GridMarkets project to process.

        Returns:
            list: A list of warning messages.
        """
        warnings = []
        for job in gm_project.jobs:
            if job.warnings:
                warnings.extend(job.warnings)
        return warnings

    node = list(gm_project.jobs)[0].submitter_node
    warnings = extractWarnings(gm_project)
    project_settings = GridMarketsProjectSettings(
        project_name=gm_project.name,
        submission_label=gm_project.submission_name,
        submission_node=node,
        default_project_name=gm_project.name,
        default_submission_label=gm_project.submission_name,
        warnings=warnings,
    )
    logger.debug(f"Extracted Project Settings: {project_settings}")
    return project_settings
