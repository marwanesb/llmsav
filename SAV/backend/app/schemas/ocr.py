from pydantic import BaseModel

class OCRProcessRequest(BaseModel):
    bucket_name: str
    object_name: str

class Base64ImageProcessRequest(BaseModel):
    base64_image: str
    filename: str
    mime_type: str