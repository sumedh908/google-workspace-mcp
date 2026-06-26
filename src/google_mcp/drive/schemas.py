"""TypedDict schemas for Drive gws output."""

from __future__ import annotations

from typing import TypedDict

__all__ = ["DriveFile", "DriveFileContent", "DriveFileList", "DriveUploadResult"]


class DriveFile(TypedDict, total=False):
    """File metadata returned by drive files list/get."""

    id: str
    name: str
    mimeType: str
    modifiedTime: str
    size: str
    parents: list[str]
    webViewLink: str


class DriveFileList(TypedDict, total=False):
    """Response from gws drive files list."""

    files: list[DriveFile]
    nextPageToken: str


class DriveFileContent(TypedDict, total=False):
    """Response from drive_read_file — inline text content or binary save path."""

    content: str
    save_to: str
    size: int


class DriveUploadResult(TypedDict, total=False):
    """Result from gws drive +upload or drive files update."""

    id: str
    name: str
    mimeType: str
    size: str
    parents: list[str]
    webViewLink: str
