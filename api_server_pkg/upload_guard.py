"""Shared early rejection for unsupported upload formats."""
import asyncio

from fastapi import HTTPException, UploadFile
from pipeline.unsupported import UnsupportedPackage, is_android_package, reject_package_file


async def validate_upload(file: UploadFile):
    try:
        if is_android_package(file.filename, file.content_type):
            raise UnsupportedPackage()
        if file.file is not None:
            await asyncio.to_thread(reject_package_file, file.file)
    except UnsupportedPackage as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
