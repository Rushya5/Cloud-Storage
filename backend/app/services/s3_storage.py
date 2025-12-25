from typing import Optional, BinaryIO
import boto3
from botocore.exceptions import ClientError
from botocore.config import Config
from datetime import timedelta
from ..core.config import settings
import io


class S3StorageService:
    def __init__(self):
        self.s3_client = None
        self.bucket_name = settings.AWS_S3_BUCKET
        
        if settings.STORAGE_BACKEND in ["s3", "minio"]:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize S3 client based on backend type"""
        config = Config(
            signature_version='s3v4',
            s3={'addressing_style': 'path'} if settings.STORAGE_BACKEND == "minio" else None
        )
        
        # For AWS S3, endpoint_url should be None (boto3 will use default)
        # For MinIO, endpoint_url should be the MinIO server URL
        endpoint_url = settings.AWS_S3_ENDPOINT_URL
        if settings.STORAGE_BACKEND == "s3":
            # Convert empty string to None for AWS S3
            endpoint_url = endpoint_url if endpoint_url and endpoint_url.strip() else None
        
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
            endpoint_url=endpoint_url,
            use_ssl=settings.AWS_S3_USE_SSL,
            config=config
        )
        
        # Ensure bucket exists
        self._ensure_bucket()
    
    def _ensure_bucket(self):
        """Create bucket if it doesn't exist"""
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
        except ClientError:
            # Bucket doesn't exist, create it
            if settings.STORAGE_BACKEND == "minio":
                self.s3_client.create_bucket(Bucket=self.bucket_name)
            else:
                self.s3_client.create_bucket(
                    Bucket=self.bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': settings.AWS_REGION}
                )
    
    def upload_file(
        self,
        file_content: BinaryIO,
        object_key: str,
        content_type: Optional[str] = None
    ) -> bool:
        """Upload file to S3/MinIO"""
        try:
            extra_args = {}
            if content_type:
                extra_args['ContentType'] = content_type
            
            self.s3_client.upload_fileobj(
                file_content,
                self.bucket_name,
                object_key,
                ExtraArgs=extra_args
            )
            return True
        except ClientError as e:
            print(f"Error uploading to S3: {e}")
            return False
    
    def download_file(self, object_key: str) -> Optional[bytes]:
        """Download file from S3/MinIO"""
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=object_key)
            return response['Body'].read()
        except ClientError as e:
            print(f"Error downloading from S3: {e}")
            return None
    
    def delete_file(self, object_key: str) -> bool:
        """Delete file from S3/MinIO"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=object_key)
            return True
        except ClientError as e:
            print(f"Error deleting from S3: {e}")
            return False
    
    def file_exists(self, object_key: str) -> bool:
        """Check if file exists in S3/MinIO"""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=object_key)
            return True
        except ClientError:
            return False
    
    def get_presigned_url(
        self,
        object_key: str,
        expiration: int = 3600,
        method: str = "get_object"
    ) -> Optional[str]:
        """Generate presigned URL for direct access"""
        try:
            url = self.s3_client.generate_presigned_url(
                method,
                Params={'Bucket': self.bucket_name, 'Key': object_key},
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            print(f"Error generating presigned URL: {e}")
            return None
    
    def get_presigned_upload_url(
        self,
        object_key: str,
        content_type: Optional[str] = None,
        expiration: int = 3600
    ) -> Optional[dict]:
        """Generate presigned POST URL for direct upload"""
        try:
            conditions = []
            fields = {}
            
            if content_type:
                conditions.append(["starts-with", "$Content-Type", content_type])
                fields['Content-Type'] = content_type
            
            post_data = self.s3_client.generate_presigned_post(
                Bucket=self.bucket_name,
                Key=object_key,
                Fields=fields,
                Conditions=conditions,
                ExpiresIn=expiration
            )
            return post_data
        except ClientError as e:
            print(f"Error generating presigned POST URL: {e}")
            return None
    
    def copy_file(self, source_key: str, destination_key: str) -> bool:
        """Copy file within S3/MinIO"""
        try:
            copy_source = {'Bucket': self.bucket_name, 'Key': source_key}
            self.s3_client.copy_object(
                CopySource=copy_source,
                Bucket=self.bucket_name,
                Key=destination_key
            )
            return True
        except ClientError as e:
            print(f"Error copying file in S3: {e}")
            return False


s3_storage = S3StorageService()

