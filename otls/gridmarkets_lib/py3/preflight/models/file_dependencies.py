"""
All the files of the preflight process are represented by a FileCache object. This
object stores file-related information such as path, size, modification time, and
existence status for an individual file. The values are cached after the first
access to avoid redundant disk access.

GridMarketsAsset contains 1 or more FileCache objects, and 1 GridMarketsAsset can
represent a single file or a sequence of files. This class contains additional data
related to the preflight process, such as the upload and download frame ranges and
the reference parameter. A GridMarketsAsset instance contains all the information
needed to submit files to the render farm.
"""
import re
from datetime import datetime
from pathlib import Path

import constants
from preflight import utils
from utility import func_library


class FileCache:
    """Stores information such as path, size, modification time, and existence status for an individual file.

    This is how files are represented in the preflight process.
    """

    def __init__(self, path):
        """Initialize the FileCache with a given file path. The path doesn't necessarily need to exist."""
        self._path = Path(path)
        self.name = self._path.name
        self._size = None
        self._modified = None
        self._exists = None

    @property
    def path(self):
        """Get the file path as a string.

        Returns:
            str: The file path as a string.
        """
        return self._path.as_posix()

    @property
    def size(self):
        """Get the size of the file in bytes.

        Returns:
            int or None: The size of the file in bytes or None if the file does not exist.
        """
        if self.exists:
            if self._size is None:
                self._size = self._path.stat().st_size
        return self._size

    @property
    def modified(self):
        """Get the last modified time of the file.

        Returns:
            str: The last modified time of the file as a string in the format "Day Mon DD HH:MM:SS YYYY". Returns an
                empty string if the file does not exist.
        """
        if self.exists:
            if self._modified is None:
                modified_time = self._path.stat().st_mtime
                self._modified = datetime.fromtimestamp(modified_time).strftime("%a %b %d %H:%M:%S %Y")
        else:
            self._modified = ""
        return self._modified

    @property
    def exists(self):
        """Check if the file exists on disk.

        Returns:
            bool: True if the file exists, False otherwise.
        """
        if self._exists is None:
            self._exists = self._path.exists() if self._path else False
        return self._exists

    def reset(self):
        """Clear the cached file information (size, modified time, and existence status)."""
        self._size = None
        self._modified = None
        self._exists = None

    def __lt__(self, other):
        return self.path < other.path

    def __repr__(self):
        return f"FileCache({self.path})"


class GridMarketsAsset:
    """Contains information about a file or a sequence of files, such as the upload and download frame ranges."""

    def __init__(
            self,
            file_paths,
            name,
            ref_parms=None,
            jobs=None,
            upload=False,
            download=False,
            extra=False,
            upload_frame_spec=None,
            download_frame_spec=None,
            default_frame_spec=None,
    ):
        """Initialize GridMarketsAsset with a list of file paths or a single file path.

        Args:
            file_paths (list[str]): List of file paths.
            name (str): The name of the file or sequence.
            ref_parms (list[hou.Parm]): A list of parameters that reference this file.
            jobs list[GridMarketsJob]: The job that this asset belongs to.
            upload (bool): Whether the file should be uploaded.
            download (bool): Whether the file should be downloaded.
            extra (bool): Whether the file was manually added by the user or collected automatically.
            upload_frame_spec (str): The frame range to upload as a string spec (i.e. "1-5,7,9-13").
            download_frame_spec (str): The frame range to download as a string spec (i.e. "1-5,7,9-13").
            default_frame_spec (str): The default frame range to upload/download as a string spec (i.e. "1-5,7,9-13").
        """
        self.source_file_paths = file_paths
        self._file_caches = [FileCache(path) for path in file_paths]
        self._file_sequence = {}
        self._file_single = None
        self.hash = utils.hashFilePaths(file_paths)
        self.name = name
        self._parent = Path(file_paths[0]).parent
        self._upload_frame_spec = upload_frame_spec
        self.default_frame_spec = default_frame_spec
        self._download_frame_spec = download_frame_spec
        self.ref_parms = ref_parms
        self.jobs = jobs
        self.extra = extra
        self.upload = upload
        self.original_upload = upload
        self.download = download
        self.original_download = download
        self.is_seq = False

        if len(file_paths) > 1:
            self.is_seq = True
            self._validateFileSequence()
            self._processFileSequence()
            self.generateMissingUploadFrames()
        else:
            self._file_single = self._file_caches[0]

    @property
    def path(self):
        """Get the path of the single file or sequence using the provided name.

        Returns:
            str: The file path of the asset.
        """
        return (self._parent / self.name).as_posix()

    @staticmethod
    def extractFrameNumber(file_path):
        """Extract the frame number from a file path if it is preceded by `_` or `.`.

        Args:
            file_path (str): The file path to analyze.

        Returns:
            int or None: The extracted frame number as an integer, or None if not found.
        """
        match = re.search(r"(.*?)([_.]\d+)\.(.+)$", str(file_path))
        if match:
            # Extract the numeric part of group(2) (the frame number) and convert it to an integer
            return int(match.group(2)[1:].lstrip('0') or '0')  # Remove leading `_` or `.`
        return None

    @staticmethod
    def generateFileName(template, frame_number):
        """Generate a file name by replacing the frame number in the template.

        Args:
            template (str): The file path template (e.g., `someName.1001.png`).
            frame_number (int): The frame number to insert.

        Returns:
            str: The generated file name.
        """
        file_name = str(Path(template).name)
        match = re.search(r"(.*?)([_.])(\d+)(\..+)$", file_name)
        if not match:
            raise ValueError(f"Invalid file name template: {template}")

        prefix, separator, digits, extension = match.groups()
        frame_format = str(int(frame_number)).zfill(len(digits))
        new_file_name = f"{prefix}{separator}{frame_format}{extension}"
        return str(Path(template).parent / new_file_name)

    def generateMissingUploadFrames(self):
        """Generate file names for missing upload frames based on the existing sequence."""
        if not self._file_sequence:
            raise ValueError("No existing frame sequence to base generation on.")

        # Use the first file in the sequence as the template
        example_file = next(iter(self._file_sequence.values())).path
        for frame in self.uploadFrames:
            if frame not in self._file_sequence:
                generated_file = self.generateFileName(example_file, frame)
                self._file_sequence[frame] = FileCache(generated_file)

    def generateMissingDownloadFrames(self):
        """Generate file names for missing download frames based on the existing sequence."""
        if not self._file_sequence:
            raise ValueError("No existing frame sequence to base generation on.")

        # Use the first file in the sequence as the template
        example_file = next(iter(self._file_sequence.values())).path
        for frame in self.downloadFrames:
            if frame not in self._file_sequence:
                generated_file = self.generateFileName(example_file, frame)
                self._file_sequence[frame] = FileCache(generated_file)

    def _processFileSequence(self):
        """Process a list of file paths to determine their frame numbers and order."""
        for file_cache in self._file_caches:
            frame = self.extractFrameNumber(file_cache.path)
            if frame is not None:
                self._file_sequence[frame] = file_cache

    def _validateFileSequence(self):
        """Check if the file sequence is valid by ensuring that files are in the same dir and have the same name."""
        if not all(file_cache.path.startswith(self._parent.as_posix()) for file_cache in self._file_caches):
            raise ValueError("All files in the sequence must be in the same directory.")

        prefix_names = [
                re.search(r"(.*?)([_.])(\d+)(\..+)$", file_cache.name).group(1)
                for file_cache in self._file_caches
            ]
        if len(set(prefix_names)) > 1:
            raise ValueError("All files in the sequence must have the same name.")

    @property
    def uploadFrameSpec(self):
        """Get the upload frame range in the string form (i.e. "1-5,7,9-13").

        Returns:
            str: The upload frame range in the string form.
        """
        return self._upload_frame_spec or self.default_frame_spec

    @uploadFrameSpec.setter
    def uploadFrameSpec(self, frame_spec):
        """Set the upload frame spec (i.e. "1-5,7,9-13") and generate missing upload frames."""
        self._upload_frame_spec = frame_spec
        if self.is_seq:
            self.generateMissingUploadFrames()

    @property
    def uploadFrameSpecIsDefault(self):
        """Check if the upload frame spec is using the default.

        Returns:
            bool: True if the upload frame spec is using the default, False otherwise.
        """
        return not bool(self._upload_frame_spec)

    @property
    def uploadFrames(self):
        """Get the upload frames as a list of integers.

        Returns:
            list[int]: The list of frame numbers to upload.
        """
        return utils.chunkFrameSpec(self.uploadFrameSpec, mode="expanded")

    @property
    def downloadFrameSpec(self):
        """Get the download frame spec in the string form (i.e. "1-5,7,9-13").

        Returns:
            str: The download frame spec in the string form.
        """
        return self._download_frame_spec or self.default_frame_spec

    @downloadFrameSpec.setter
    def downloadFrameSpec(self, frame_spec):
        """Set the download frame spec (i.e. "1-5,7,9-13")."""
        self._download_frame_spec = frame_spec
        if self.is_seq:
            self.generateMissingDownloadFrames()

    @property
    def downloadFrameSpecIsDefault(self):
        """Check if the download frame spec is using the default.

        Returns:
            bool: True if the download frame spec is using the default, False otherwise.
        """
        return not bool(self._download_frame_spec)

    @property
    def downloadFrames(self):
        """Get the download frames as a list of integers.

        Returns:
            list[int]: The list of frame numbers to download.
        """
        return utils.chunkFrameSpec(self.downloadFrameSpec, mode="expanded")

    def getDownloadFiles(self):
        """Set and return the list of file caches to download based on the download frame range.

        Returns:
            list[FileCache]: The list of file caches to download.
        """
        if not self.is_seq:
            return [self._file_single]
        return [self._file_sequence[frame] for frame in self.downloadFrames if frame in self._file_sequence]

    def getUploadFiles(self):
        """Set and return the list of file caches to upload based on the upload frame range.

        Returns:
            list[FileCache]: The list of file caches to upload.
        """
        if not self.is_seq:
            return [self._file_single]
        return [self._file_sequence[frame] for frame in self.uploadFrames if frame in self._file_sequence]

    def getFile(self, frame=None):
        """Retrieve the file cache for a specific frame or the default file.

        Args:
            frame: The frame index. If None, the default file is returned.

        Returns:
            FileCache: The FileCache associated with the frame, or the default FileCache if frame is None.
        """
        if frame is None:
            return self._file_single
        return self._file_sequence.get(frame)

    def exists(self, frame=None):
        """Check if the file for a specific frame or the default file exists on disk.

        Args:
            frame: The frame index. If None, the default file is checked.

        Returns:
            bool: True if the file exists, False otherwise.
        """
        file_cache = self.getFile(frame)
        return file_cache.exists if file_cache else False

    def size(self, frame=None):
        """Get the size in bytes of the file for a specific frame or the default file.

        Args:
            frame: The frame index. If None, the default file is used.

        Returns:
            int or None: File size in bytes, or None if the file does not exist.
        """
        file_cache = self.getFile(frame)
        if file_cache and file_cache.exists:
            return file_cache.size
        return None

    def allFilesExist(self):
        """Check if all upload files in the sequence exist on disk. If only a default file exists, check it.

        Returns:
            bool: True if all files or the default file exist, False otherwise.
        """
        if self._file_single:
            return self._file_single.exists
        return all(file_cache.exists for file_cache in self.getUploadFiles())

    def anyFilesExist(self):
        """Check if any upload files in the sequence exist on disk. If only a default file exists, check it.

        Returns:
            bool: True if all files or the default file exist, False otherwise.
        """
        if self._file_single:
            return self._file_single.exists
        return any(file_cache.exists for file_cache in self.getUploadFiles())

    def totalSize(self):
        """Calculate the total size of all files in the sequence in bytes. If only a default file exists, return its size.

        Returns:
            int or None: Total size in bytes.
        """
        if self._file_single:
            if self._file_single.exists:
                return self._file_single.size
        else:
            size = sum(file_cache.size for file_cache in self.getUploadFiles() if file_cache.exists)
            if size:
                return size

    def validateForbiddenLinuxPaths(self):
        """Check if the file path is in the list of forbidden Linux paths.

        Returns:
            bool: True if the file path is valid and is not in the list of forbidden Linux paths, False otherwise.
        """
        if self.path.startswith(constants.PREFLIGHT.forbidden_linux_paths):
            return False
        return True

    def validateBadCharacters(self):
        """Check if the file path contains any forbidden characters.

        Returns:
            bool: True if the file path is valid and does not contain any forbidden characters, False otherwise.
        """
        if self._file_single:
            has_bad_chars = re.findall(constants.PREFLIGHT.allowed_chars, self._file_single.path)
        else:
            has_bad_chars = any(re.findall(constants.PREFLIGHT.allowed_chars, upload_path.path) for upload_path in self.getUploadFiles())
        if has_bad_chars:
            return False
        return True

    def dumpUserSettings(self):
        """Serialize the user-controlled attributes of the GridMarketsAsset instance to a dictionary.

        Returns:
            dict: A dictionary containing the user-controlled serialized data of the GridMarketsAsset instance.
        """
        user_settings = {
            "name": self.name,
            "upload": self.upload,
            "original_upload": self.original_upload,
            "download": self.download,
            "original_download": self.original_download,
            "extra": self.extra,
            "upload_frame_spec": self._upload_frame_spec,
            "download_frame_spec": self._download_frame_spec,
        }
        # If it's an extra node, add the default frame spec. If we don't save it we won't be able to know what the
        # default frame spec was when the node was created.
        if self.extra:
            user_settings["default_frame_spec"] = self.default_frame_spec
        return user_settings

    def loadUserSettings(self, user_settings):
        """Load the serialized user settings.

        Args:
            user_settings (dict): A dictionary containing the serialized data of a GridMarketsAsset instance.
        """
        self.name = user_settings.get("name", self.name)
        self.upload = user_settings.get("upload", self.upload)
        self.original_upload = user_settings.get("original_upload", self.original_upload)
        self.download = user_settings.get("download", self.download)
        self.original_download = user_settings.get("original_download", self.original_download)
        self.extra = user_settings.get("extra", self.extra)
        self._upload_frame_spec = user_settings.get("upload_frame_spec", self._upload_frame_spec)
        self._download_frame_spec = user_settings.get("download_frame_spec", self._download_frame_spec)
        if self.extra:
            self.default_frame_spec = user_settings.get("default_frame_spec", self.default_frame_spec)

    def reset(self):
        """Reset the cached file information."""
        for file_cache in self._file_caches:
            file_cache.reset()

    def __lt__(self, other):
        """
        Compare this GridMarketsAsset instance with another to determine their order.

        The comparison is based on the directory depth, type (directory or file), and
        order of their paths.

        Args:
            other (GridMarketsAsset): The other GridMarketsAsset instance to compare with.

        Returns:
            bool: True if this instance is considered less than the other instance, False otherwise.
        """
        # Compare by directory depth
        if len(Path(self.path).parts) != len(Path(other.path).parts):
            return len(Path(self.path).parts) < len(Path(other.path).parts)

        self_is_dir = bool(self._file_caches)
        other_is_dir = bool(other._file_caches)
        if self_is_dir != other_is_dir:
            return self_is_dir < other_is_dir # Directories are "less than" files

        # If same depth and type, sort alphabetically
        return self.path < other.path

    def __repr__(self):
        common_str = (f"GridMarketsAsset(name={self.name!r}, ref_parms={self.ref_parms!r}, jobs={self.jobs!r}, "
                    f"upload={self.upload!r}, download={self.download!r}, extra={self.extra!r}, "
                    f"upload_frame_spec={self._upload_frame_spec!r}, download_frame_spec={self._download_frame_spec!r}, "
                    f"default_frame_spec={self.default_frame_spec!r}) -")
        if self.is_seq:
            return common_str + f"Sequence: {self.path!r} of size {len(self._file_sequence)!r})"
        return common_str + f"Single: {self.path!r})"


def createGMAssetsFromUnexpandedPaths(unexpanded_file_paths, upload=True, download=False, extra=True, default_frame_spec=None):
    """Create GridMarketsAsset instances from a list of unexpanded file paths.

      Args:
          unexpanded_file_paths (iterable[str]): List of file paths with Houdini variables to be expanded.
          upload (bool, optional): Whether the files should be uploaded. Defaults to True.
          download (bool, optional): Whether the files should be downloaded. Defaults to False.
          extra (bool, optional): Whether the files were manually added by the user or collected automatically. Defaults to True.
          default_frame_spec (str, optional): The default frame range to upload/download as a string spec (i.e. "1-5,7,9-13"). Defaults to None.

      Returns:
          list[GridMarketsAsset]: List of created GridMarketsAsset instances.
      """
    assets = []
    for file_path in unexpanded_file_paths:
        expanded_paths = list(func_library.expandHoudiniVariables(file_path, constants.RE.perFrameSpec))
        asset = GridMarketsAsset(expanded_paths, name=Path(file_path).name, upload=upload, download=download, extra=extra, default_frame_spec=default_frame_spec)
        assets.append(asset)
    return assets
