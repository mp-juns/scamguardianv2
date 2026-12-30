"""Reject unsupported Android packages before media conversion or external checks."""
from email.message import Message
from pathlib import Path
from urllib.parse import unquote
from zipfile import BadZipFile, ZipFile


class UnsupportedPackage(ValueError):
    def __init__(self):
        super().__init__("지원하지 않는 Android 설치 파일입니다. 텍스트나 지원되는 미디어를 입력하세요.")


def is_android_package(source: str, content_type: str = "") -> bool:
    if (content_type or "").partition(";")[0].strip().lower() == "application/vnd.android.package-archive":
        return True
    value = unquote(str(source or "").strip()).lower()
    path = value.split("#", 1)[0].split("?", 1)[0].rstrip("/ .")
    return (path.endswith(".apk") or "/api/apk-dummy/" in path
            or value.split("#", 1)[0].endswith(".apk"))


def is_package_source(source: str) -> bool:
    """An ordinary sentence mentioning a filename is still text."""
    raw = str(source or "").strip()
    if not is_android_package(raw):
        return False
    if raw.lower().startswith(("http://", "https://", "/", "./", "../")) or len(raw.split()) == 1:
        return True
    try:
        return Path(raw).is_file()
    except (OSError, ValueError):
        return False


def reject_response(response):
    """Check the final redirect and attachment filename before reading the body."""
    headers = {k.lower(): v for k, v in response.headers.items()}
    msg = Message()
    msg["Content-Disposition"] = headers.get("content-disposition", "")
    if is_android_package(getattr(response, "url", ""), headers.get("content-type", "")) or \
            is_android_package(msg.get_filename()):
        raise UnsupportedPackage()


def reject_package_file(file):
    """Read only the ZIP directory. Never unpack a sample. Restore upload position."""
    if isinstance(file, (str, Path)):
        if is_android_package(file):
            raise UnsupportedPackage()
        with open(file, "rb") as stream:
            return reject_package_file(stream)
    start = file.tell()
    try:
        file.seek(0)
        if file.read(4) != b"PK\x03\x04":
            return
        with ZipFile(file) as archive:
            if "AndroidManifest.xml" in archive.NameToInfo:
                raise UnsupportedPackage()
    except BadZipFile:
        return
    finally:
        file.seek(start)
