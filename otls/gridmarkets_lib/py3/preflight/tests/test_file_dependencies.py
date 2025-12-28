import unittest
from pathlib import Path
from unittest.mock import patch

from preflight.models.file_dependencies import FileCache
from preflight.models.file_dependencies import GridMarketsAsset


class TestFileCache(unittest.TestCase):

    @patch("preflight.models.file_dependencies.Path")
    def test_file_path_as_string(self, mock_path):
        mock_path.return_value.as_posix.return_value = "/path/to/file"
        file_cache = FileCache("/path/to/file")
        self.assertEqual(file_cache.path, "/path/to/file")

    @patch("preflight.models.file_dependencies.Path")
    def test_file_size_in_bytes(self, mock_path):
        mock_path.return_value.stat.return_value.st_size = 1024
        file_cache = FileCache("/path/to/file")
        self.assertEqual(file_cache.size, 1024)

    @patch("preflight.models.file_dependencies.Path")
    def test_file_does_not_exist(self, mock_path):
        mock_path.return_value.exists.return_value = False
        file_cache = FileCache("/path/to/file")
        self.assertFalse(file_cache.exists)

    @patch("preflight.models.file_dependencies.Path")
    def test_file_does_exist(self, mock_path):
        mock_path.return_value.exists.return_value = True
        file_cache = FileCache("/path/to/file")
        self.assertTrue(file_cache.exists)

    @patch("preflight.models.file_dependencies.Path")
    def test_last_modified_time(self, mock_path):
        mock_path.return_value.stat.return_value.st_mtime = 1609459200
        file_cache = FileCache("/path/to/file")
        self.assertEqual(file_cache.modified, "Fri Jan 01 01:00:00 2021")

    @patch("preflight.models.file_dependencies.Path")
    def test_reset_cached_file_information(self, mock_path):
        mock_path.return_value.exists.return_value = True
        mock_path.return_value.stat.return_value.st_size = 1024
        mock_path.return_value.stat.return_value.st_mtime = 1609459200
        file_cache = FileCache("/path/to/file")
        self.assertTrue(file_cache.exists)
        self.assertTrue(file_cache.size)
        self.assertTrue(file_cache.modified)
        file_cache.reset()
        self.assertIsNone(file_cache._size)
        self.assertIsNone(file_cache._modified)
        self.assertIsNone(file_cache._exists)


class TestGridMarketsAsset(unittest.TestCase):

    def setUp(self):
        self.single_asset = GridMarketsAsset(
            file_paths=["/path/to/file1"],
            name="file1",
            upload=True,
            download=False,
            extra=False,
            default_frame_spec='1'
        )
        self.seq_asset = GridMarketsAsset(
            file_paths=["/path/to/file.0001.exr", "/path/to/file.0002.exr", "/path/to/file.0003.exr"],
            name="file.$F4.exr",
            upload=True,
            download=False,
            extra=False,
            default_frame_spec='1-3'
        )

    def test_asset_path(self):
        self.assertEqual(self.single_asset.path, Path("/path/to/file1").as_posix())
        self.assertEqual(self.seq_asset.path, (Path("/path/to") / "file.$F4.exr").as_posix())

    def test_extract_frame_number(self):
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file_0.png"), 0)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file_1.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file_01.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file_001.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file_0001.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file_1001.png"), 1001)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("/test/10/file_1001.png"), 1001)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("/test/10/file_v01_1001.png"), 1001)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file.1.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file.01.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file.001.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file.0001.png"), 1)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("file.1001.png"), 1001)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("/test/10/file.1001.png"), 1001)
        self.assertEqual(GridMarketsAsset.extractFrameNumber("/test/10/file_v10.1001.png"), 1001)
        self.assertIsNone(GridMarketsAsset.extractFrameNumber("file.png"))

    def test_generate_file_name(self):
        self.assertEqual(GridMarketsAsset.generateFileName("file.1001.png", 1), "file.0001.png")
        self.assertEqual(GridMarketsAsset.generateFileName("/path/file.1001.png", 1), "/path/file.0001.png")
        self.assertEqual(GridMarketsAsset.generateFileName("file.1001.png", 100), "file.0100.png")
        self.assertEqual(GridMarketsAsset.generateFileName("file_100.png", 1), "file_001.png")

    def test_validate_file_sequence(self):
        self.seq_asset._validateFileSequence()

    def test_validate_file_sequence_raises_error_for_different_directories(self):
        with self.assertRaises(ValueError):
            GridMarketsAsset(
                file_paths=["/path/to/file_001.png", "/another_path/to/file_002.png"],
                name="file_$F3.png",
            )

    def test_validate_file_sequence_raises_error_for_different_names(self):
        with self.assertRaises(ValueError):
            GridMarketsAsset(
                file_paths=["/path/to/file_001.png", "/path/to/another_file_002.png"],
                name="file_$F3.png",
            )

    @patch("preflight.models.file_dependencies.utils")
    def test_dump_user_settings(self, mock_utils):
        expected_settings = {
            "name": "file1",
            "upload": True,
            "original_upload": True,
            "download": False,
            "original_download": False,
            "extra": False,
            "upload_frame_spec": None,
            "download_frame_spec": None,
        }
        self.assertEqual(self.single_asset.dumpUserSettings(), expected_settings)

    @patch("preflight.models.file_dependencies.utils")
    def test_load_user_settings(self, mock_utils):
        user_settings = {
            "name": "file.$F4.exr",
            "upload": False,
            "original_upload": True,
            "download": True,
            "original_download": False,
            "extra": False,
            "upload_frame_spec": "1-5",
            "download_frame_spec": "1-5",
        }
        self.seq_asset.loadUserSettings(user_settings)
        self.assertEqual(self.seq_asset.name, "file.$F4.exr")
        self.assertFalse(self.seq_asset.upload)
        self.assertTrue(self.seq_asset.original_upload)
        self.assertTrue(self.seq_asset.download)
        self.assertFalse(self.seq_asset.original_download)
        self.assertFalse(self.seq_asset.extra)
        self.assertEqual(self.seq_asset._upload_frame_spec, "1-5")
        self.assertEqual(self.seq_asset._download_frame_spec, "1-5")
        self.assertEqual(self.seq_asset.default_frame_spec, "1-3")

    def test_upload_frames(self):
        self.assertEqual(self.seq_asset.uploadFrames, [1, 2, 3])

    def test_download_frames(self):
        self.assertEqual(self.seq_asset.downloadFrames, [1, 2, 3])

    def test_upload_frames_with_custom_spec(self):
        self.seq_asset.uploadFrameSpec = "1-5"
        self.assertEqual(self.seq_asset.uploadFrames, [1, 2, 3, 4, 5])

    def test_download_frames_with_custom_spec(self):
        self.seq_asset.downloadFrameSpec = "1-5"
        self.assertEqual(self.seq_asset.downloadFrames, [1, 2, 3, 4, 5])

    def test_upload_frames_with_empty_spec(self):
        self.seq_asset.uploadFrameSpec = ""
        self.assertEqual(self.seq_asset.uploadFrames, [1, 2, 3])  # Should use the default frame spec

    def test_download_frames_with_empty_spec(self):
        self.seq_asset.downloadFrameSpec = ""
        self.assertEqual(self.seq_asset.downloadFrames, [1, 2, 3])  # Should use the default frame spec

    def test_upload_frames_with_none_spec(self):
        self.seq_asset.uploadFrameSpec = None
        self.assertEqual(self.seq_asset.uploadFrames, [1, 2, 3])  # Should use the default frame spec

    def test_download_frames_with_none_spec(self):
        self.seq_asset.downloadFrameSpec = None
        self.assertEqual(self.seq_asset.downloadFrames, [1, 2, 3])  # Should use the default frame spec

    def test_get_upload_files(self):
        upload_files = [f.path for f in sorted(self.seq_asset.getUploadFiles())]
        self.assertEqual(upload_files, [
            "/path/to/file.0001.exr",
            "/path/to/file.0002.exr",
            "/path/to/file.0003.exr"
        ])

    def test_get_download_files(self):
        download_files = [f.path for f in sorted(self.seq_asset.getDownloadFiles())]
        self.assertEqual(download_files, [
            "/path/to/file.0001.exr",
            "/path/to/file.0002.exr",
            "/path/to/file.0003.exr"
        ])

    def test_get_upload_files_after_changing_frames(self):
        self.seq_asset.uploadFrameSpec = "2-3"
        upload_files = [f.path for f in sorted(self.seq_asset.getUploadFiles())]
        self.assertEqual(upload_files, [
            "/path/to/file.0002.exr",
            "/path/to/file.0003.exr"
        ])

    def test_get_download_files_after_changing_frames(self):
        self.seq_asset.downloadFrameSpec = "2-3"
        download_files = [f.path for f in sorted(self.seq_asset.getDownloadFiles())]
        self.assertEqual(download_files, [
            "/path/to/file.0002.exr",
            "/path/to/file.0003.exr"
        ])

    def test_get_upload_files_after_changing_frames_with_pattern(self):
        self.seq_asset.uploadFrameSpec = "1-5x2"
        upload_files = [f.path for f in sorted(self.seq_asset.getUploadFiles())]
        self.assertEqual(upload_files, [
            "/path/to/file.0001.exr",
            "/path/to/file.0003.exr",
            "/path/to/file.0005.exr"
        ])

    def test_get_download_files_after_changing_frames_with_pattern(self):
        self.seq_asset.downloadFrameSpec = "1-5x2"
        download_files = [f.path for f in sorted(self.seq_asset.getDownloadFiles())]
        self.assertEqual(download_files, [
            "/path/to/file.0001.exr",
            "/path/to/file.0003.exr",
            "/path/to/file.0005.exr"
        ])

    def test_get_file_default(self):
        self.assertEqual(self.single_asset.getFile().path, "/path/to/file1")

    def test_get_file_specific_frame(self):
        self.assertEqual(self.seq_asset.getFile(2).path, "/path/to/file.0002.exr")
        self.assertEqual(self.seq_asset.getFile(3).path, "/path/to/file.0003.exr")

    def test_get_file_nonexistent_frame(self):
        self.assertIsNone(self.seq_asset.getFile(4))

    def test_get_upload_files_single(self):
        self.assertEqual(self.single_asset.getUploadFiles()[0].path, "/path/to/file1")

    def test_get_download_files_single(self):
        self.single_asset.download = True
        self.assertEqual(self.single_asset.getDownloadFiles()[0].path, "/path/to/file1")

    @patch("preflight.models.file_dependencies.Path.exists", return_value=True)
    def test_exists_single(self, mock_exists):
        self.assertTrue(self.single_asset.exists())

    @patch("preflight.models.file_dependencies.Path.exists", return_value=True)
    def test_exists_seq(self, mock_exists):
        self.assertTrue(self.seq_asset.exists(1))
        self.assertTrue(self.seq_asset.exists(2))
        self.assertTrue(self.seq_asset.exists(3))
        self.assertFalse(self.seq_asset.exists(4))

    @patch("preflight.models.file_dependencies.Path.stat")
    def test_size_single(self, mock_stat):
        mock_stat.return_value.st_size = 1024
        self.assertEqual(self.single_asset.size(), 1024)

    @patch("preflight.models.file_dependencies.Path.stat")
    def test_size_seq(self, mock_stat):
        mock_stat.return_value.st_size = 1024
        self.assertEqual(self.seq_asset.size(1), 1024)
        self.assertEqual(self.seq_asset.size(2), 1024)
        self.assertEqual(self.seq_asset.size(3), 1024)
        self.assertIsNone(self.seq_asset.size(4))

    @patch("preflight.models.file_dependencies.Path.exists", return_value=True)
    def test_all_files_exist_single(self, mock_exists):
        self.assertTrue(self.single_asset.allFilesExist())

    @patch("preflight.models.file_dependencies.Path.exists", return_value=True)
    def test_all_files_exist_seq(self, mock_exists):
        self.assertTrue(self.seq_asset.allFilesExist())

    @patch("preflight.models.file_dependencies.Path.exists", return_value=True)
    def test_any_files_exist_single(self, mock_exists):
        self.assertTrue(self.single_asset.anyFilesExist())

    @patch("preflight.models.file_dependencies.Path.exists", return_value=True)
    def test_any_files_exist_seq(self, mock_exists):
        self.assertTrue(self.seq_asset.anyFilesExist())

    @patch("preflight.models.file_dependencies.Path.stat")
    def test_total_size_single(self, mock_stat):
        mock_stat.return_value.st_size = 1024
        self.assertEqual(self.single_asset.totalSize(), 1024)

    @patch("preflight.models.file_dependencies.Path.stat")
    def test_total_size_seq(self, mock_stat):
        mock_stat.return_value.st_size = 1024
        self.assertEqual(self.seq_asset.totalSize(), 3072)


if __name__ == '__main__':
    unittest.main()
