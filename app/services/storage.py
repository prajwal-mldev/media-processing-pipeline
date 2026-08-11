import os
import uuid
import hashlib
from fastapi import UploadFile
from app.core.config import settings
from app.api.errors import FileTooLargeError

def save_upload_file(upload_file: UploadFile, directory: str = settings.STORAGE_DIR, max_size: int = 10 * 1024 * 1024) -> dict:
    """"""
    # Create directory if it doesn't exist
    if not os.path.exists(directory):
        os.makedirs(directory)
        
    # Generate unique filename for storage
    unique_id = str(uuid.uuid4())
    # Try to keep original extension if available, else omit
    ext = os.path.splitext(upload_file.filename)[1] if upload_file.filename else ""
    storage_filename = f"{unique_id}{ext}"
    storage_path = os.path.join(directory, storage_filename)
    
    sha256_hash = hashlib.sha256()
    file_size = 0
    
    # Save file and calculate hash in chunks
    try:
        with open(storage_path, "wb") as f_out:
            while True:
                chunk = upload_file.file.read(8192)
                if not chunk:
                    break
                
                file_size += len(chunk)
                if file_size > max_size:
                    raise FileTooLargeError()
                    
                f_out.write(chunk)
                sha256_hash.update(chunk)
    except FileTooLargeError as e:
        if os.path.exists(storage_path):
            os.remove(storage_path) # Cleanup partial file
        raise e
            
    # Reset file pointer if someone else needs it later
    upload_file.file.seek(0)
    
    return {
        "storage_path": storage_path,
        "filename": storage_filename,
        "sha256": sha256_hash.hexdigest(),
        "size_bytes": file_size
    }
