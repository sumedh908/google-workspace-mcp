"""Tests for google_mcp.drive.tools."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from google_mcp.runner import GwsError
from google_mcp.drive.tools import (
    drive_list_files,
    drive_read_file,
    drive_read_metadata,
    drive_update_file,
    drive_upload_file,
)

_FILE_LIST = {
    "files": [
        {"id": "f1", "name": "report.pdf", "mimeType": "application/pdf", "modifiedTime": "2026-05-01T10:00:00Z"},
        {"id": "f2", "name": "data.csv", "mimeType": "text/csv", "modifiedTime": "2026-05-02T10:00:00Z"},
    ]
}
_FILE_META = {"id": "f1", "name": "report.pdf", "mimeType": "application/pdf", "webViewLink": "https://..."}
_UPLOAD_RESULT = {"id": "new1", "name": "report.pdf", "mimeType": "application/pdf"}


class TestDriveListFiles:
    def test_or_query_is_parenthesised(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", return_value=_FILE_LIST) as mock:
            drive_list_files(folder_id="folder123", query="name = 'a' or name = 'b'")
        args = mock.call_args[0][0]
        params = json.loads(args[args.index("--params") + 1])
        assert params["q"] == (
            "'folder123' in parents and (name = 'a' or name = 'b') and trashed=false"
        )

    def test_happy_path(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", return_value=_FILE_LIST):
            result = drive_list_files()
        assert result == _FILE_LIST

    def test_folder_id_added_to_query(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", return_value=_FILE_LIST) as mock:
            drive_list_files(folder_id="folder123")
        args = mock.call_args[0][0]
        params_str = args[args.index("--params") + 1]
        assert "folder123" in params_str

    def test_invalid_folder_returns_error(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", side_effect=GwsError("not found", exit_code=1)):
            result = drive_list_files(folder_id="bad-folder")
        assert "error" in result

    def test_auth_error_includes_hint(self) -> None:
        with patch(
            "google_mcp.drive.tools.run_gws",
            side_effect=GwsError("auth", exit_code=2, stderr="auth required"),
        ):
            result = drive_list_files()
        assert "gws auth login" in result["hint"]


class TestDriveReadMetadata:
    def test_happy_path(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", return_value=_FILE_META) as mock:
            result = drive_read_metadata(file_id="f1")
        assert result == _FILE_META
        args = mock.call_args[0][0]
        assert "f1" in args[args.index("--params") + 1]

    def test_gws_error_returns_error_dict(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", side_effect=GwsError("api error", exit_code=1)):
            result = drive_read_metadata(file_id="bad")
        assert "error" in result


class TestDriveUploadFile:
    def test_happy_path(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value=_UPLOAD_RESULT) as mock:
            result = drive_upload_file(file_path=tmp_path)
        assert result == _UPLOAD_RESULT
        args = mock.call_args[0][0]
        assert "+upload" in args

    def test_nonexistent_path_returns_error(self) -> None:
        result = drive_upload_file(file_path="/nonexistent/path/file.txt")
        assert "error" in result
        assert "not found" in result["error"].lower()

    def test_directory_path_returns_error(self) -> None:
        result = drive_upload_file(file_path="C:/Windows")
        assert "error" in result
        assert "not a file" in result["error"].lower()

    def test_folder_id_passed(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value=_UPLOAD_RESULT) as mock:
            drive_upload_file(file_path=tmp_path, folder_id="parent123")
        args = mock.call_args[0][0]
        assert "--parent" in args
        assert "parent123" in args

    def test_gws_quota_error_returns_error_dict(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = tmp.name
        with patch(
            "google_mcp.drive.tools.run_gws",
            side_effect=GwsError("quota exceeded", exit_code=1, stderr="storageQuotaExceeded"),
        ):
            result = drive_upload_file(file_path=tmp_path)
        assert "error" in result
        assert "quota" in result["error"].lower()


def _run_gws_writing(content: bytes):
    """Return a run_gws side_effect that writes content to the -o path in args."""
    def _side_effect(args):
        o_idx = args.index("-o")
        Path(args[o_idx + 1]).write_bytes(content)
        return None
    return _side_effect


class TestDriveReadFile:
    def test_text_file_returns_inline_content(self) -> None:
        csv_bytes = b"col1,col2\n1,2\n"
        with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(csv_bytes)):
            result = drive_read_file(file_id="f1")
        assert result["content"] == "col1,col2\n1,2\n"
        assert result["size"] == len(csv_bytes)
        assert "save_to" not in result

    def test_text_file_with_save_to_includes_path(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            save_path = tmp.name
        csv_bytes = b"a,b\n1,2\n"
        with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(csv_bytes)):
            result = drive_read_file(file_id="f1", save_to=save_path)
        assert result["content"] == "a,b\n1,2\n"
        assert result["save_to"] == save_path

    def test_binary_file_without_save_to_returns_error(self) -> None:
        binary_bytes = bytes(range(256))
        with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(binary_bytes)):
            result = drive_read_file(file_id="f1")
        assert "error" in result
        assert "save_to" in result["error"]
        assert result["size"] == 256

    def test_binary_file_with_save_to_returns_path_and_size(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            save_path = tmp.name
        binary_bytes = bytes(range(256))
        with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(binary_bytes)):
            result = drive_read_file(file_id="f1", save_to=save_path)
        assert result["save_to"] == save_path
        assert result["size"] == 256
        assert "content" not in result

    def test_export_as_calls_export_command(self) -> None:
        doc_bytes = b"Hello world"
        with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(doc_bytes)) as mock:
            result = drive_read_file(file_id="1doc", export_as="text/plain")
        args = mock.call_args[0][0]
        assert "export" in args
        assert "text/plain" in args[args.index("--params") + 1]
        assert result["content"] == "Hello world"

    def test_download_uses_alt_media_param(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(b"data")) as mock:
            drive_read_file(file_id="f1")
        args = mock.call_args[0][0]
        assert "get" in args
        assert "alt" in args[args.index("--params") + 1]
        assert "media" in args[args.index("--params") + 1]

    def test_gws_error_returns_error_dict(self) -> None:
        with patch("google_mcp.drive.tools.run_gws", side_effect=GwsError("not found", exit_code=1)):
            result = drive_read_file(file_id="bad")
        assert "error" in result

    def test_auth_error_includes_hint(self) -> None:
        with patch(
            "google_mcp.drive.tools.run_gws",
            side_effect=GwsError("auth", exit_code=2, stderr="auth required"),
        ):
            result = drive_read_file(file_id="f1")
        assert "gws auth login" in result["hint"]

    def test_temp_file_cleaned_up_after_inline_read(self) -> None:
        created_paths: list[str] = []
        original_mkstemp = tempfile.mkstemp

        def tracking_mkstemp(*args, **kwargs):
            fd, path = original_mkstemp(*args, **kwargs)
            created_paths.append(path)
            return fd, path

        with patch("google_mcp.drive.tools.tempfile.mkstemp", side_effect=tracking_mkstemp):
            with patch("google_mcp.drive.tools.run_gws", side_effect=_run_gws_writing(b"text")):
                drive_read_file(file_id="f1")

        assert created_paths, "mkstemp should have been called"
        assert not Path(created_paths[0]).exists(), "temp file should be cleaned up"


class TestDriveUpdateFile:
    def test_happy_path_returns_updated_metadata(self) -> None:
        updated = {"id": "f1", "name": "new.csv", "mimeType": "text/csv", "modifiedTime": "2026-06-26T10:00:00Z"}
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value=updated):
            result = drive_update_file(file_id="f1", file_path=tmp_path)
        assert result == updated

    def test_update_passes_upload_flag(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value={}) as mock:
            drive_update_file(file_id="f1", file_path=tmp_path)
        args = mock.call_args[0][0]
        assert "--upload" in args
        assert tmp_path in args

    def test_name_passed_in_json_body(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value={}) as mock:
            drive_update_file(file_id="f1", file_path=tmp_path, name="renamed.csv")
        args = mock.call_args[0][0]
        json_body = args[args.index("--json") + 1]
        assert "renamed.csv" in json_body

    def test_description_passed_in_json_body(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value={}) as mock:
            drive_update_file(file_id="f1", file_path=tmp_path, description="Q2 report")
        args = mock.call_args[0][0]
        json_body = args[args.index("--json") + 1]
        assert "Q2 report" in json_body

    def test_no_json_flag_when_no_metadata(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", return_value={}) as mock:
            drive_update_file(file_id="f1", file_path=tmp_path)
        args = mock.call_args[0][0]
        assert "--json" not in args

    def test_nonexistent_path_returns_error(self) -> None:
        result = drive_update_file(file_id="f1", file_path="/nonexistent/file.csv")
        assert "error" in result
        assert "not found" in result["error"].lower()

    def test_directory_path_returns_error(self) -> None:
        result = drive_update_file(file_id="f1", file_path="C:/Windows")
        assert "error" in result
        assert "not a file" in result["error"].lower()

    def test_gws_error_returns_error_dict(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch("google_mcp.drive.tools.run_gws", side_effect=GwsError("forbidden", exit_code=1)):
            result = drive_update_file(file_id="bad", file_path=tmp_path)
        assert "error" in result

    def test_auth_error_includes_hint(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        with patch(
            "google_mcp.drive.tools.run_gws",
            side_effect=GwsError("auth", exit_code=2, stderr="auth required"),
        ):
            result = drive_update_file(file_id="f1", file_path=tmp_path)
        assert "gws auth login" in result["hint"]
