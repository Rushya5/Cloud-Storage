from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from typing import List, Optional
from datetime import datetime, UTC
from ..schemas.file import (
    FileUploadResponse, FileMetadataResponse, FileVersionResponse,
    BulkDeleteRequest, BulkMoveRequest, BulkOperationResponse, SearchRequest,
    FileAccessRequest, FileWriteRequest
)
from ..services.storage_service import storage_service
from ..services.lock_service import lock_service
from ..services.sharing_service import sharing_service
from ..services.folder_service import folder_service
from ..services.activity_service import activity_service
from ..services.quota_service import quota_service
from ..services.antivirus_service import antivirus_service
from ..services.user_service import user_service
from ..services.websocket_service import ws_manager
from fastapi import Request
from ..core.security import get_current_user
from ..core.config import settings
from ..models.share import Permission
import os
import uuid
import mimetypes
from pathlib import Path

router = APIRouter(prefix="/files", tags=["files"])


async def verify_write_passkey(user_id: str, passkey: Optional[str], action: str, file_id: Optional[str] = None) -> bool:
    """Verify passkey for write operations and notify admin on unauthorized attempts"""
    user = user_service.get_user_by_id(user_id)
    
    # If user has no passkey set, allow operation
    if not user or not user.write_passkey:
        return True
    
    # If passkey is provided and matches, allow operation
    if passkey and user_service.verify_passkey(user_id, passkey):
        return True
    
    # Unauthorized attempt - notify admin
    if file_id:
        metadata = storage_service.get_file(file_id)
        if metadata and metadata.owner_id != user_id:
            # User trying to write to file they don't own
            await ws_manager.notify_unauthorized_write_attempt(
                file_id=file_id,
                user_id=user_id,
                user_email=user.email,
                action=action
            )
    
    return False


@router.get("/upload/presigned")
async def get_presigned_upload_url(
    filename: str = Query(...),
    content_type: str = Query("application/octet-stream"),
    current_user: dict = Depends(get_current_user)
):
    """Get presigned URL for direct upload to S3/MinIO"""
    if settings.STORAGE_BACKEND not in ["s3", "minio"]:
        raise HTTPException(status_code=400, detail="Presigned URLs only available for S3/MinIO backend")
    
    from ..services.s3_storage import s3_storage
    file_id = str(uuid.uuid4())
    file_extension = Path(filename).suffix
    stored_filename = f"{file_id}{file_extension}"
    object_key = f"files/{stored_filename}"
    
    post_data = s3_storage.get_presigned_upload_url(object_key, content_type=content_type)
    if not post_data:
        raise HTTPException(status_code=500, detail="Failed to generate presigned URL")
    
    return {
        "upload_url": post_data["url"],
        "fields": post_data["fields"],
        "file_id": file_id,
        "object_key": object_key
    }


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    compress: bool = Query(False),
    folder_id: Optional[str] = Query(None),
    passkey: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
    request: Request = None
):
    # Verify write passkey
    if not await verify_write_passkey(current_user["sub"], passkey, "upload"):
        raise HTTPException(
            status_code=403,
            detail="Write passkey required. Please provide your write passkey to upload files."
        )
    
    # Verify folder if provided
    if folder_id:
        folder = folder_service.get_folder(folder_id)
        if not folder:
            raise HTTPException(status_code=404, detail="Folder not found")
        if folder.owner_id != current_user["sub"] and not current_user.get("is_admin"):
            # Check if user has write permission via sharing
            has_write_permission = sharing_service.check_permission(
                folder_id, current_user["sub"], Permission.WRITE
            )
            if not has_write_permission:
                # Notify admin about unauthorized write attempt
                await ws_manager.notify_unauthorized_write_attempt(
                    file_id=folder_id,
                    user_id=current_user["sub"],
                    user_email=current_user["email"],
                    action="upload_to_folder"
                )
                raise HTTPException(status_code=403, detail="Access denied to folder")
        
        # Check if parent folder is locked
        folder_lock = lock_service.get_folder_lock(folder_id)
        if folder_lock and folder_lock.user_id != current_user["sub"]:
            raise HTTPException(
                status_code=423,
                detail=f"Folder is locked by {folder_lock.user_email}"
            )
    
    # Save file temporarily for antivirus scan
    import tempfile
    import os
    temp_file = None
    
    try:
        # Save to temporary file for scanning
        if antivirus_service.enabled:
            temp_file = tempfile.NamedTemporaryFile(delete=False)
            content = await file.read()
            temp_file.write(content)
            temp_file.close()
            file.file = open(temp_file.name, 'rb')
            
            # Scan file
            is_safe, error_msg = antivirus_service.scan_file(temp_file.name)
            if not is_safe:
                os.unlink(temp_file.name)
                raise HTTPException(status_code=400, detail=error_msg)
        
        metadata = await storage_service.save_file(
            file_content=file.file,
            filename=file.filename,
            content_type=file.content_type,
            owner_id=current_user["sub"],
            owner_email=current_user["email"],
            compress=compress,
            folder_id=folder_id
        )
        
        # Clean up temp file
        if temp_file and os.path.exists(temp_file.name):
            os.unlink(temp_file.name)
        
        # Log activity
        ip_address = request.client.host if request else None
        activity_service.log_activity(
            user_id=current_user["sub"],
            user_email=current_user["email"],
            action="upload",
            resource_type="file",
            resource_id=metadata.id,
            details=f"Uploaded {file.filename}",
            ip_address=ip_address
        )
    except ValueError as e:
        # Clean up temp file on error
        if temp_file and os.path.exists(temp_file.name):
            os.unlink(temp_file.name)
        if "too large" in str(e).lower():
            raise HTTPException(status_code=413, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Clean up temp file on error
        if temp_file and os.path.exists(temp_file.name):
            os.unlink(temp_file.name)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    
    return FileUploadResponse(**metadata.to_dict())


@router.get("/", response_model=List[FileMetadataResponse])
async def list_files(
    current_user: dict = Depends(get_current_user),
    all_files: bool = Query(False),
    folder_id: Optional[str] = Query(None),
    shared: bool = Query(False),
    tag_id: Optional[str] = Query(None)
):
    if shared:
        # Get files shared with user
        shared_file_ids = sharing_service.get_shared_files(current_user["sub"])
        files = [storage_service.get_file(fid) for fid in shared_file_ids]
        files = [f for f in files if f is not None]
    elif all_files and current_user.get("is_admin"):
        files = storage_service.get_all_files()
    else:
        files = storage_service.get_all_files(user_id=current_user["sub"])
    
    # Filter by folder if specified
    if folder_id:
        files = [f for f in files if f.folder_id == folder_id]
    
    # Filter by tag if specified
    if tag_id:
        from ..services.tag_service import tag_service
        tagged_file_ids = tag_service.get_files_by_tag(tag_id, current_user["sub"])
        files = [f for f in files if f.id in tagged_file_ids]
    
    result = []
    for file in files:
        lock_info = None
        lock = lock_service.get_lock(file.id)
        if lock:
            lock_info = lock.to_dict()
        
        file_dict = file.to_dict()
        file_dict["lock_info"] = lock_info
        
        # Add tags to response
        from ..services.tag_service import tag_service
        tags = tag_service.get_file_tags(file.id)
        file_dict["tags"] = [{"id": t.id, "name": t.name, "color": t.color} for t in tags]
        
        result.append(FileMetadataResponse(**file_dict))
    
    return result


@router.get("/{file_id}", response_model=FileMetadataResponse)
async def get_file_metadata(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Check if user owns the file, is admin, or has share access
    is_owner = metadata.owner_id == current_user["sub"]
    is_admin = current_user.get("is_admin", False)
    
    share_permission = sharing_service.get_user_share_permission(file_id, current_user["sub"])
    is_shared = share_permission is not None
    
    if not is_owner and not is_admin and not is_shared:
        raise HTTPException(status_code=403, detail="Access denied")
    
    lock_info = None
    lock = lock_service.get_lock(file_id)
    if lock:
        lock_info = lock.to_dict()
    
    file_dict = metadata.to_dict()
    file_dict["lock_info"] = lock_info
    
    # Add share permission if file is shared
    if is_shared:
        file_dict["share_permission"] = share_permission.value
    
    # Add tags to response
    from ..services.tag_service import tag_service
    tags = tag_service.get_file_tags(file_id)
    file_dict["tags"] = [{"id": t.id, "name": t.name, "color": t.color} for t in tags]
    
    return FileMetadataResponse(**file_dict)


@router.post("/{file_id}/verify-access")
async def verify_file_access(
    file_id: str,
    request: FileAccessRequest,
    current_user: dict = Depends(get_current_user)
):
    """Verify password to access a locked file"""
    password = request.password
    from ..services.user_service import user_service
    from ..utils.redis_client import get_redis
    from datetime import datetime, UTC, timedelta
    
    # Check if file is locked
    lock = lock_service.get_lock(file_id)
    if not lock:
        raise HTTPException(status_code=400, detail="File is not locked")
    
    # Verify file-specific lock password
    if not lock_service.verify_lock_password(file_id, password):
        raise HTTPException(status_code=401, detail="Invalid file lock password")
    
    # Store verified access in cache (valid for 1 hour)
    redis_client = get_redis()
    access_key = f"file_access:{file_id}:{current_user['sub']}"
    if redis_client:
        redis_client.setex(access_key, 3600, "verified")
    else:
        # In-memory fallback
        if not hasattr(verify_file_access, '_verified_access'):
            verify_file_access._verified_access = {}
        verify_file_access._verified_access[access_key] = datetime.now(UTC) + timedelta(hours=1)
    
    return {"message": "Access verified", "expires_in": 3600}


@router.get("/{file_id}/download")
async def download_file(
    file_id: str,
    current_user: dict = Depends(get_current_user),
    presigned: bool = Query(False),
    password: Optional[str] = Query(None),
    passkey: Optional[str] = Query(None)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Check if user owns the file or is admin
    is_owner = metadata.owner_id == current_user["sub"]
    is_admin = current_user.get("is_admin", False)
    
    # Check if file is shared with user
    from ..services.sharing_service import sharing_service
    from ..models.share import Permission
    from ..services.user_service import user_service
    share_permission = sharing_service.get_user_share_permission(file_id, current_user["sub"])
    is_shared = share_permission is not None
    
    # For shared files with write permission, require user's own write passkey for download
    if is_shared and share_permission == Permission.WRITE:
        if not passkey:
            raise HTTPException(
                status_code=403,
                detail="Write passkey required to download files shared with write permission. Please provide your write passkey."
            )
        # Verify the passkey belongs to the current user (their own write passkey)
        if not user_service.verify_passkey(current_user["sub"], passkey):
            raise HTTPException(
                status_code=403,
                detail="Invalid write passkey. Please contact the admin to get your write passkey."
            )
    
    # Check access: user must own file, be admin, or have share access
    if not is_owner and not is_admin and not is_shared:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if file is locked
    lock = lock_service.get_lock(file_id)
    if lock:
        # Check if user has verified access
        from ..utils.redis_client import get_redis
        from datetime import datetime, UTC
        from ..services.user_service import user_service
        
        access_key = f"file_access:{file_id}:{current_user['sub']}"
        has_verified_access = False
        
        redis_client = get_redis()
        if redis_client:
            has_verified_access = redis_client.get(access_key) is not None
        else:
            # In-memory fallback
            if hasattr(verify_file_access, '_verified_access'):
                verified_time = verify_file_access._verified_access.get(access_key)
                if verified_time and datetime.now(UTC) < verified_time:
                    has_verified_access = True
        
        # If password provided, verify it (file-specific lock password)
        if password:
            if lock_service.verify_lock_password(file_id, password):
                # Store verified access
                if redis_client:
                    redis_client.setex(access_key, 3600, "verified")
                else:
                    if not hasattr(verify_file_access, '_verified_access'):
                        verify_file_access._verified_access = {}
                    verify_file_access._verified_access[access_key] = datetime.now(UTC) + timedelta(hours=1)
                has_verified_access = True
        
        if not has_verified_access:
            raise HTTPException(
                status_code=403,
                detail="File is locked. Lock password required to access."
            )
    
    # For S3/MinIO, return presigned URL if requested
    if presigned and settings.STORAGE_BACKEND in ["s3", "minio"]:
        url = storage_service.get_presigned_download_url(file_id)
        if url:
            return {"download_url": url, "expires_in": 3600}
    
    file_path = storage_service.get_file_path(file_id)
    
    # For S3/MinIO, download and stream
    if settings.STORAGE_BACKEND in ["s3", "minio"]:
        from ..services.s3_storage import s3_storage
        file_data = s3_storage.download_file(file_path)
        if not file_data:
            raise HTTPException(status_code=404, detail="File not found in storage")
        
        return Response(
            content=file_data,
            media_type=metadata.content_type,
            headers={"Content-Disposition": f'attachment; filename="{metadata.original_filename}"'}
        )
    
    # For filesystem
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(
        path=file_path,
        filename=metadata.original_filename,
        media_type=metadata.content_type
    )


@router.delete("/{file_id}")
async def delete_file(
    file_id: str,
    passkey: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Verify write passkey
    if not await verify_write_passkey(current_user["sub"], passkey, "delete", file_id):
        raise HTTPException(
            status_code=403,
            detail="Write passkey required. Please provide your write passkey to delete files."
        )
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        # Check if user has delete permission via sharing
        has_delete_permission = sharing_service.check_permission(
            file_id, current_user["sub"], Permission.DELETE
        )
        if not has_delete_permission:
            # Notify admin about unauthorized write attempt
            await ws_manager.notify_unauthorized_write_attempt(
                file_id=file_id,
                user_id=current_user["sub"],
                user_email=current_user["email"],
                action="delete"
            )
            raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if file is locked
    if lock_service.is_locked(file_id) and not lock_service.is_locked_by_user(file_id, current_user["sub"]):
        raise HTTPException(status_code=423, detail="File is locked by another user")
    
    # Check if parent folder is locked
    if metadata.folder_id:
        folder_lock = lock_service.get_folder_lock(metadata.folder_id)
        if folder_lock and folder_lock.user_id != current_user["sub"]:
            raise HTTPException(
                status_code=423,
                detail=f"Parent folder is locked by {folder_lock.user_email}"
            )
    
    success = storage_service.delete_file(file_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete file")
    
    lock_service.force_release_lock(file_id)
    
    return {"message": "File deleted successfully"}


@router.get("/{file_id}/versions", response_model=List[FileVersionResponse])
async def list_file_versions(
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Check if user owns the file, is admin, or has share access
    is_owner = metadata.owner_id == current_user["sub"]
    is_admin = current_user.get("is_admin", False)
    
    share_permission = sharing_service.get_user_share_permission(file_id, current_user["sub"])
    is_shared = share_permission is not None
    
    if not is_owner and not is_admin and not is_shared:
        raise HTTPException(status_code=403, detail="Access denied")
    
    versions = storage_service.get_file_versions(file_id)
    return [FileVersionResponse(**v.to_dict()) for v in versions]


@router.post("/{file_id}/versions", response_model=FileVersionResponse)
async def create_new_version(
    file_id: str,
    file: UploadFile = File(...),
    passkey: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Verify write passkey
    if not await verify_write_passkey(current_user["sub"], passkey, "create_version", file_id):
        raise HTTPException(
            status_code=403,
            detail="Write passkey required. Please provide your write passkey to create file versions."
        )
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        # Check if user has write permission via sharing
        has_write_permission = sharing_service.check_permission(
            file_id, current_user["sub"], Permission.WRITE
        )
        if not has_write_permission:
            # Notify admin about unauthorized write attempt
            await ws_manager.notify_unauthorized_write_attempt(
                file_id=file_id,
                user_id=current_user["sub"],
                user_email=current_user["email"],
                action="create_version"
            )
            raise HTTPException(status_code=403, detail="Access denied")
    
    if not lock_service.is_locked_by_user(file_id, current_user["sub"]):
        raise HTTPException(status_code=423, detail="File must be locked before creating a new version")
    
    # Check if parent folder is locked
    if metadata.folder_id:
        folder_lock = lock_service.get_folder_lock(metadata.folder_id)
        if folder_lock and folder_lock.user_id != current_user["sub"]:
            raise HTTPException(
                status_code=423,
                detail=f"Parent folder is locked by {folder_lock.user_email}"
            )
    
    try:
        version = await storage_service.save_file_version(
            file_id=file_id,
            file_content=file.file,
            filename=file.filename,
            user_id=current_user["sub"]
        )
    except ValueError as e:
        if "too large" in str(e).lower():
            raise HTTPException(status_code=413, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    
    return FileVersionResponse(**version.to_dict())


@router.post("/{file_id}/versions/{version_number}/restore")
async def restore_file_version(
    file_id: str,
    version_number: int,
    current_user: dict = Depends(get_current_user)
):
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not lock_service.is_locked_by_user(file_id, current_user["sub"]):
        raise HTTPException(status_code=423, detail="File must be locked before restoring a version")
    
    success = storage_service.restore_version(file_id, version_number)
    if not success:
        raise HTTPException(status_code=404, detail="Version not found")
    
    return {"message": f"Restored to version {version_number}"}


@router.get("/search", response_model=List[FileMetadataResponse])
async def search_files(
    q: Optional[str] = Query(None),
    file_type: Optional[str] = Query(None),
    folder_id: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("name"),
    sort_order: Optional[str] = Query("asc"),
    current_user: dict = Depends(get_current_user)
):
    """Search files with filters"""
    # Get user's files
    files = storage_service.get_all_files(user_id=current_user["sub"])
    
    # Filter by folder
    if folder_id:
        files = [f for f in files if f.folder_id == folder_id]
    
    # Filter by file type (extension)
    if file_type:
        files = [f for f in files if f.original_filename.lower().endswith(f".{file_type.lower()}")]
    
    # Search in filename
    if q:
        query_lower = q.lower()
        files = [
            f for f in files
            if query_lower in f.original_filename.lower()
        ]
    
    # Sort
    reverse = sort_order.lower() == "desc"
    if sort_by == "name":
        files.sort(key=lambda x: x.original_filename.lower(), reverse=reverse)
    elif sort_by == "date":
        files.sort(key=lambda x: x.created_at, reverse=reverse)
    elif sort_by == "size":
        files.sort(key=lambda x: x.size, reverse=reverse)
    
    result = []
    for file in files:
        lock_info = None
        lock = lock_service.get_lock(file.id)
        if lock:
            lock_info = lock.to_dict()
        
        file_dict = file.to_dict()
        file_dict["lock_info"] = lock_info
        result.append(FileMetadataResponse(**file_dict))
    
    return result


@router.options("/preview-public/{preview_token}")
async def preview_file_public_options(preview_token: str):
    """Handle CORS preflight for public preview endpoint"""
    return Response(
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Max-Age": "3600",
        }
    )


@router.get("/preview-public/{preview_token}")
async def preview_file_public(preview_token: str, request: Request):
    """Public preview endpoint for Office documents (uses temporary token) - No authentication required"""
    from ..utils.redis_client import get_redis
    from datetime import datetime, UTC
    
    # Log access attempt for debugging
    print(f"Public preview access: token={preview_token[:10]}..., method={request.method}")
    
    # Get file_id from token
    redis_client = get_redis()
    token_key = f"preview_token:{preview_token}"
    
    if redis_client:
        token_data = redis_client.get(token_key)
        if not token_data:
            raise HTTPException(
                status_code=404, 
                detail="Preview token expired or invalid",
                headers={"Access-Control-Allow-Origin": "*"}
            )
        token_str = token_data.decode('utf-8') if isinstance(token_data, bytes) else token_data
        file_id, user_id = token_str.split(':', 1)
    else:
        # Fallback to in-memory
        if not hasattr(preview_file_public, '_preview_tokens'):
            preview_file_public._preview_tokens = {}
        token_data = preview_file_public._preview_tokens.get(preview_token)
        if not token_data or datetime.now(UTC).timestamp() > token_data['expires_at']:
            raise HTTPException(
                status_code=404, 
                detail="Preview token expired or invalid",
                headers={"Access-Control-Allow-Origin": "*"}
            )
        file_id = token_data['file_id']
        user_id = token_data['user_id']
    
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(
            status_code=404, 
            detail="File not found",
            headers={"Access-Control-Allow-Origin": "*"}
        )
    
    content_type = metadata.content_type or mimetypes.guess_type(metadata.original_filename)[0] or "application/octet-stream"
    file_path = storage_service.get_file_path(file_id)
    
    # CORS headers for all responses
    cors_headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Expose-Headers": "*",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "public, max-age=3600",
    }
    
    # For S3/MinIO
    if settings.STORAGE_BACKEND in ["s3", "minio"]:
        from ..services.s3_storage import s3_storage
        file_data = s3_storage.download_file(file_path)
        if not file_data:
            raise HTTPException(
                status_code=404, 
                detail="File not found in storage",
                headers=cors_headers
            )
        
        return Response(
            content=file_data,
            media_type=content_type,
            headers={
                **cors_headers,
                "Content-Disposition": f'inline; filename="{metadata.original_filename}"',
            }
        )
    
    # For filesystem
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(
            status_code=404, 
            detail="File not found on disk",
            headers=cors_headers
        )
    
    return FileResponse(
        path=file_path,
        media_type=content_type,
        headers={
            **cors_headers,
            "Content-Disposition": f'inline; filename="{metadata.original_filename}"',
        }
    )


@router.get("/{file_id}/preview")
async def preview_file(
    file_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    viewer: Optional[str] = Query(None),  # 'google' or 'office' for Office docs
    password: Optional[str] = Query(None)
):
    """Preview file content (for images, text files, Office documents, etc.)"""
    metadata = storage_service.get_file(file_id)
    if not metadata:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Check access - user must own file, be admin, or have share access (read or write)
    is_owner = metadata.owner_id == current_user["sub"]
    is_admin = current_user.get("is_admin", False)
    
    share_permission = sharing_service.get_user_share_permission(file_id, current_user["sub"])
    is_shared = share_permission is not None
    
    if not is_owner and not is_admin and not is_shared:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if file is locked
    lock = lock_service.get_lock(file_id)
    if lock:
        # Check if user has verified access
        from ..utils.redis_client import get_redis
        from datetime import datetime, UTC, timedelta
        from ..services.user_service import user_service
        
        access_key = f"file_access:{file_id}:{current_user['sub']}"
        has_verified_access = False
        
        redis_client = get_redis()
        if redis_client:
            has_verified_access = redis_client.get(access_key) is not None
        else:
            # In-memory fallback
            if hasattr(verify_file_access, '_verified_access'):
                verified_time = verify_file_access._verified_access.get(access_key)
                if verified_time and datetime.now(UTC) < verified_time:
                    has_verified_access = True
        
        # If password provided, verify it (file-specific lock password)
        if password:
            if lock_service.verify_lock_password(file_id, password):
                # Store verified access
                if redis_client:
                    redis_client.setex(access_key, 3600, "verified")
                else:
                    if not hasattr(verify_file_access, '_verified_access'):
                        verify_file_access._verified_access = {}
                    verify_file_access._verified_access[access_key] = datetime.now(UTC) + timedelta(hours=1)
                has_verified_access = True
        
        if not has_verified_access:
            raise HTTPException(
                status_code=403,
                detail="File is locked. Lock password required to access."
            )
    
    content_type = metadata.content_type or mimetypes.guess_type(metadata.original_filename)[0] or "application/octet-stream"
    
    # Office document types
    office_types = {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
        "application/msword": "doc",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
        "application/vnd.ms-powerpoint": "ppt",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
        "application/vnd.ms-excel": "xls",
    }
    
    # Check if it's an Office document
    is_office_doc = content_type in office_types or any(
        metadata.original_filename.lower().endswith(ext) 
        for ext in ['.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx']
    )
    
    # For Office documents, create a temporary public share for viewing
    if is_office_doc:
        # Create a temporary public share (expires in 1 hour) for viewing
        import secrets
        from ..utils.redis_client import get_redis
        
        # Generate a temporary preview token
        preview_token = secrets.token_urlsafe(32)
        token_key = f"preview_token:{preview_token}"
        
        # Store file_id and user_id in token (expires in 1 hour)
        try:
            redis_client = get_redis()
            if redis_client:
                redis_client.setex(token_key, 3600, f"{file_id}:{current_user['sub']}")
            else:
                # Fallback to in-memory storage
                if not hasattr(preview_file, '_preview_tokens'):
                    preview_file._preview_tokens = {}
                preview_file._preview_tokens[preview_token] = {
                    'file_id': file_id,
                    'user_id': current_user['sub'],
                    'expires_at': datetime.now(UTC).timestamp() + 3600
                }
        except Exception as e:
            # If token storage fails, still try to create the URL
            # The public endpoint will handle invalid tokens gracefully
            print(f"Warning: Failed to store preview token: {e}")
        
        # Generate public preview URL
        # Try to get base URL from request, fallback to settings
        try:
            if request:
                # Get the host from request headers (more reliable for external access)
                host = request.headers.get('host', request.url.netloc)
                scheme = request.url.scheme
                api_base_url = f"{scheme}://{host}"
            else:
                api_base_url = getattr(settings, 'API_BASE_URL', 'http://localhost:8000')
        except Exception:
            # Fallback to settings if request parsing fails
            api_base_url = getattr(settings, 'API_BASE_URL', 'http://localhost:8000')
        
        preview_url = f"{api_base_url}/files/preview-public/{preview_token}"
        
        # Log for debugging
        print(f"Generated preview URL: {preview_url}")
        print(f"Preview token: {preview_token[:10]}...")
        
        # URL encode the preview URL for Google Docs Viewer
        from urllib.parse import quote_plus
        encoded_preview_url = quote_plus(preview_url)
        
        return {
            "type": "office",
            "preview_url": preview_url,
            "file_name": metadata.original_filename,
            "content_type": content_type,
            "google_viewer": f"https://docs.google.com/viewer?url={encoded_preview_url}&embedded=true",
            "office_viewer": f"https://view.officeapps.live.com/op/embed.aspx?src={encoded_preview_url}",
            "note": "Office documents can be viewed using Google Docs Viewer or Microsoft Office Online Viewer"
        }
    
    file_path = storage_service.get_file_path(file_id)
    
    # For S3/MinIO, download file first
    if settings.STORAGE_BACKEND in ["s3", "minio"]:
        from ..services.s3_storage import s3_storage
        file_data = s3_storage.download_file(file_path)
        if not file_data:
            raise HTTPException(status_code=404, detail="File not found in storage")
        
        # For images and PDFs, return file directly
        if content_type.startswith("image/") or content_type == "application/pdf":
            return Response(
                content=file_data,
                media_type=content_type
            )
        
        # For text files, return content
        if content_type.startswith("text/") or content_type in ["application/json", "application/xml"]:
            return Response(content=file_data, media_type=content_type)
        
        # For other types, return as download
        return Response(
            content=file_data,
            media_type=content_type,
            headers={"Content-Disposition": f'attachment; filename="{metadata.original_filename}"'}
        )
    
    # For filesystem
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    # For images and PDFs, return file directly
    if content_type.startswith("image/") or content_type == "application/pdf":
        return FileResponse(
            path=file_path,
            media_type=content_type
        )
    
    # For text files, return content
    if content_type.startswith("text/") or content_type in ["application/json", "application/xml"]:
        with open(file_path, "rb") as f:
            content = f.read()
        return Response(content=content, media_type=content_type)
    
    # For other types, return as download
    return FileResponse(
        path=file_path,
        filename=metadata.original_filename,
        media_type=content_type
    )


@router.post("/bulk-delete", response_model=BulkOperationResponse)
async def bulk_delete_files(
    request: BulkDeleteRequest,
    current_user: dict = Depends(get_current_user)
):
    """Delete multiple files"""
    deleted_count = 0
    errors = []
    
    for file_id in request.file_ids:
        try:
            metadata = storage_service.get_file(file_id)
            if not metadata:
                errors.append(f"File {file_id} not found")
                continue
            
            if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
                errors.append(f"Access denied to file {file_id}")
                continue
            
            if lock_service.is_locked(file_id) and not lock_service.is_locked_by_user(file_id, current_user["sub"]):
                errors.append(f"File {file_id} is locked")
                continue
            
            # Check if parent folder is locked
            if metadata.folder_id:
                folder_lock = lock_service.get_folder_lock(metadata.folder_id)
                if folder_lock and folder_lock.user_id != current_user["sub"]:
                    errors.append(f"File {file_id} parent folder is locked")
                    continue
            
            if storage_service.delete_file(file_id):
                lock_service.force_release_lock(file_id)
                sharing_service.delete_file_shares(file_id)
                deleted_count += 1
        except Exception as e:
            errors.append(f"Error deleting {file_id}: {str(e)}")
    
    message = f"Deleted {deleted_count} file(s)"
    if errors:
        message += f", {len(errors)} error(s)"
    
    return BulkOperationResponse(
        success=deleted_count > 0,
        message=message,
        affected_count=deleted_count
    )


@router.get("/recent", response_model=List[FileMetadataResponse])
async def get_recent_files(
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """Get recently accessed files"""
    # Get recent activities for user
    activities = activity_service.get_user_activities(current_user["sub"], limit=limit * 2)
    
    # Extract unique file IDs from activities
    file_ids = []
    seen = set()
    for activity in activities:
        if activity.get("resource_type") == "file" and activity.get("resource_id") not in seen:
            file_ids.append(activity["resource_id"])
            seen.add(activity["resource_id"])
            if len(file_ids) >= limit:
                break
    
    # Get file metadata
    files = [storage_service.get_file(fid) for fid in file_ids]
    files = [f for f in files if f is not None]
    
    result = []
    for file in files:
        lock_info = None
        lock = lock_service.get_lock(file.id)
        if lock:
            lock_info = lock.to_dict()
        
        file_dict = file.to_dict()
        file_dict["lock_info"] = lock_info
        
        # Add tags
        from ..services.tag_service import tag_service
        tags = tag_service.get_file_tags(file.id)
        file_dict["tags"] = [{"id": t.id, "name": t.name, "color": t.color} for t in tags]
        
        result.append(FileMetadataResponse(**file_dict))
    
    return result


@router.post("/bulk-move", response_model=BulkOperationResponse)
async def bulk_move_files(
    request: BulkMoveRequest,
    current_user: dict = Depends(get_current_user)
):
    """Move multiple files to a folder"""
    # Verify folder if provided
    if request.folder_id:
        folder = folder_service.get_folder(request.folder_id)
        if not folder:
            raise HTTPException(status_code=404, detail="Folder not found")
        if folder.owner_id != current_user["sub"] and not current_user.get("is_admin"):
            raise HTTPException(status_code=403, detail="Access denied to folder")
    
    moved_count = 0
    errors = []
    
    for file_id in request.file_ids:
        try:
            metadata = storage_service.get_file(file_id)
            if not metadata:
                errors.append(f"File {file_id} not found")
                continue
            
            if metadata.owner_id != current_user["sub"] and not current_user.get("is_admin"):
                errors.append(f"Access denied to file {file_id}")
                continue
            
            # Update folder_id
            metadata.folder_id = request.folder_id
            metadata.updated_at = datetime.now(UTC)
            moved_count += 1
        except Exception as e:
            errors.append(f"Error moving {file_id}: {str(e)}")
    
    message = f"Moved {moved_count} file(s)"
    if errors:
        message += f", {len(errors)} error(s)"
    
    return BulkOperationResponse(
        success=moved_count > 0,
        message=message,
        affected_count=moved_count
    )
