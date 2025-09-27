import os
import magic
from pathlib import Path
from fastapi import UploadFile, HTTPException, status
from typing import List

# Define allowed file types and their MIME types
ALLOWED_FILE_TYPES = {
    "csv": ["text/csv", "application/csv", "text/plain"],
    "pdf": ["application/pdf"],
    "ofx": ["application/xml", "text/xml", "application/x-ofx"],
    "qfx": ["application/xml", "text/xml", "application/x-qfx"],
    "qbo": ["application/xml", "text/xml", "application/x-qbo"]
}

# Define maximum file size (10MB)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB in bytes

def validate_file_type(file: UploadFile) -> str:
    """
    Validate the file type and return the file extension.
    """
    # Get file extension
    filename = file.filename
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File name is required"
        )
    
    file_ext = filename.split('.')[-1].lower()
    
    # Check if file extension is allowed
    if file_ext not in ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type .{file_ext} is not supported"
        )
    
    # Check MIME type if available
    if file.content_type:
        allowed_mime_types = ALLOWED_FILE_TYPES.get(file_ext, [])
        if file.content_type not in allowed_mime_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"MIME type {file.content_type} is not supported for .{file_ext} files"
            )
    
    return file_ext

def validate_file_size(file: UploadFile) -> None:
    """
    Validate the file size.
    """
    # Check file size
    file.file.seek(0, os.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {MAX_FILE_SIZE / (1024 * 1024):.1f}MB"
        )

def secure_filename(filename: str) -> str:
    """
    Generate a secure filename.
    """
    # This is a simplified version - in a real implementation,
    # you would use a more secure method to generate filenames
    import uuid
    file_ext = filename.split('.')[-1] if '.' in filename else ''
    return f"{uuid.uuid4()}.{file_ext}"

def save_upload_file(upload_file: UploadFile, destination: Path) -> None:
    """
    Save an uploaded file to the specified destination.
    """
    try:
        with destination.open("wb") as buffer:
            buffer.write(upload_file.file.read())
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error saving file: {str(e)}"
        )

def validate_file_content(file_path: Path, file_ext: str) -> None:
    """
    Validate the content of the file using magic number detection.
    """
    try:
        # Get file MIME type using magic
        mime = magic.from_file(str(file_path), mime=True)
        
        # Check if MIME type is allowed for the file extension
        allowed_mime_types = ALLOWED_FILE_TYPES.get(file_ext, [])
        if mime not in allowed_mime_types:
            # Remove the file
            file_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File content does not match expected type for .{file_ext} files"
            )
    except Exception as e:
        # Remove the file
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error validating file content: {str(e)}"
        )