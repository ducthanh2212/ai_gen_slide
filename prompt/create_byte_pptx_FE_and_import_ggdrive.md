You are an expert Python developer. Based on the existing project structure and code from the previous prompts (auto_slide_generator project with FastAPI, python-pptx, Gemini API, Google auth, draft features, etc.), update the two existing slide generation APIs to return PPTX bytes for FE preview/render, and add a new API to export the PPTX directly to the user's Google Drive using the access token from Google login. Do not change the existing structure, other endpoints, or code logic—ensure no errors or breaks in current functionality. Only update relevant files for these changes and add new ones if needed. The project remains API-only.
Update to Existing Features: Return PPTX Bytes for Preview

Update the two slide generation endpoints (/generate-presentation and /generate-from-outline) to generate PPTX in memory and return bytes instead of file path/URL.
Use io.BytesIO to create PPTX stream in memory, then return as StreamingResponse for efficient byte transfer.
Keep original logic: Generate outline, validate, build PPTX—but now optionally return bytes.
FE can receive bytes to preview/render (e.g., using JS libraries like pptxjs or Office Viewer).

New Feature: Export PPTX to Google Drive

Add a new API to upload the generated PPTX bytes directly to the user's Google Drive.
Endpoint: POST /export-to-drive

Input: JSON body with { "pptx_bytes": bytes (base64 encoded if needed, but prefer binary; or integrate with generation), "folder_id": str (optional Drive folder), "access_token": str (required, from Google login) }.
Logic: Receive PPTX bytes (or generate if integrated), upload to Drive using google-api-python-client with MediaIoBaseUpload from BytesIO.
Return: JSON { "status": "success", "drive_link": str (e.g., https://drive.google.com/file/d/{file_id}/view) } or error.


Use existing Google auth setup (access_token from /auth/google/callback).

Updates to Project Structure

No new dependencies (use existing google-api-python-client, io).
app/main.py: Update /generate-presentation and /generate-from-outline to return StreamingResponse with PPTX bytes. Add new /export-to-drive endpoint, import new uploader function.
app/services/pptx_builder.py: Update build_pptx (and refine variants) to always return BytesIO stream (generate in memory), remove disk save.
app/services/drive_uploader.py: Update or add function export_to_drive(pptx_stream: BytesIO, access_token: str, file_name: str = 'output.pptx', folder_id: str = None) → str (drive_link). Use MediaIoBaseUpload for upload.
app/schemas.py: Add ExportInput (pptx_bytes: bytes or str (base64), folder_id: str = None, access_token: str).
README.md: Update sections for generation endpoints (now return bytes), add new export endpoint with curl example (handle binary post).

Detailed Implementation Steps

PPTX Builder Update (app/services/pptx_builder.py):

Modify build_pptx (and similar for from-outline) to use memory:
pythonimport io
def build_pptx(outline, theme):
    prs = Presentation()
    # ... (existing build logic: add slides, templates, images, etc.)
    stream = io.BytesIO()
    prs.save(stream)
    stream.seek(0)  # Reset for reading
    return stream  # Return BytesIO for flexibility



Main API Update for Generation Endpoints (app/main.py):

For /generate-presentation and /generate-from-outline:
pythonfrom fastapi.responses import StreamingResponse
@app.post("/generate-presentation")
async def generate_presentation(input: PresentationInput):
    # Existing logic: generate outline, validate
    stream = build_pptx(outline, input.theme)  # Now returns BytesIO
    return StreamingResponse(stream, media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation", headers={"Content-Disposition": "inline; filename=output.pptx"})

Similar for /generate-from-outline.




Drive Uploader Update (app/services/drive_uploader.py):

Function for export:
pythonfrom googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from google.oauth2.credentials import Credentials
def export_to_drive(pptx_stream: io.BytesIO, access_token: str, file_name: str = 'output.pptx', folder_id: str = None):
    credentials = Credentials(token=access_token)
    service = build('drive', 'v3', credentials=credentials)
    metadata = {'name': file_name}
    if folder_id:
        metadata['parents'] = [folder_id]
    media = MediaIoBaseUpload(pptx_stream, mimetype='application/vnd.openxmlformats-officedocument.presentationml.presentation', resumable=True)
    file = service.files().create(body=metadata, media_body=media, fields='id').execute()
    return f"https://drive.google.com/file/d/{file.get('id')}/view"



New Export Endpoint (app/main.py):

@app.post("/export-to-drive")
async def export_to_drive(input: ExportInput):
Assume pptx_bytes is base64; decode to BytesIO
import base64
pptx_data = base64.b64decode(input.pptx_bytes)
stream = io.BytesIO(pptx_data)
drive_link = export_to_drive(stream, input.access_token, folder_id=input.folder_id)
return {"status": "success", "drive_link": drive_link}


Schemas Update (app/schemas.py):

class ExportInput(BaseModel): pptx_bytes: str  # Base64 encoded bytes, folder_id: str = None, access_token: str.



Best Practices

Use StreamingResponse for large bytes to avoid memory overload.
Handle base64 for pptx_bytes in input to make API JSON-friendly (FE encode bytes to base64 before post).
Error handling: 400 for invalid base64/token, 500 for upload fail.
Keep disk save optional if needed (add param), but default to bytes.
Test: Ensure generation returns downloadable/previewable PPTX bytes, export uploads to Drive without errors.
README: Add curl examples for updated endpoints (use --output file.pptx for download), and export post with base64 payload.

Implement this update now, generating/updating code file by file without altering existing logic or structure.