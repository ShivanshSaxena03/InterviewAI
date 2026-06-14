import os
import shutil
import logging
from typing import Optional
from app.config import settings

logger = logging.getLogger("StorageService")

class S3StorageService:
    def __init__(self):
        # We try to import boto3. If it's not installed or settings are mock, we fallback to local storage
        self.use_s3 = False
        self.bucket = settings.AWS_S3_BUCKET
        self.endpoint = settings.AWS_S3_ENDPOINT
        
        if settings.AWS_ACCESS_KEY_ID != "minioadmin" or os.environ.get("USE_S3") == "true":
            try:
                import boto3
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                    endpoint_url=self.endpoint,
                    region_name=settings.AWS_DEFAULT_REGION
                )
                self.use_s3 = True
                logger.info("S3 client initialized successfully.")
            except Exception as e:
                logger.warning(f"Failed to initialize S3 client: {e}. Falling back to local storage.")
                
        # Ensure local media folder exists
        self.local_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
        os.makedirs(self.local_dir, exist_ok=True)
        os.makedirs(os.path.join(self.local_dir, "resumes"), exist_ok=True)
        os.makedirs(os.path.join(self.local_dir, "recordings"), exist_ok=True)
        os.makedirs(os.path.join(self.local_dir, "reports"), exist_ok=True)

    def upload_file(self, local_filepath: str, s3_key: str) -> str:
        """
        Uploads a local file to S3 or copies it to the local media uploads directory.
        Returns the public URL of the uploaded file.
        """
        filename = os.path.basename(local_filepath)
        
        if self.use_s3:
            try:
                self.s3_client.upload_file(
                    local_filepath,
                    self.bucket,
                    s3_key,
                    ExtraArgs={'ACL': 'public-read'}
                )
                url = f"{self.endpoint or 'https://s3.amazonaws.com'}/{self.bucket}/{s3_key}"
                logger.info(f"File {filename} uploaded to S3: {url}")
                return url
            except Exception as e:
                logger.error(f"S3 Upload failed for {filename}: {e}. Falling back to local copy.")

        # Local storage fallback
        dest_path = os.path.join(self.local_dir, s3_key)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.copy2(local_filepath, dest_path)
        
        # Local public url (relative or served via static files at /uploads)
        url = f"{settings.BACKEND_URL}/uploads/{s3_key}"
        logger.info(f"File {filename} saved locally: {url}")
        return url

    def get_local_path(self, s3_key: str) -> str:
        return os.path.join(self.local_dir, s3_key)

storage_service = S3StorageService()
