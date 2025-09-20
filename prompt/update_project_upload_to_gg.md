**Prompt for Updating Python Project: Add Google Login API and PPTX Upload to Google Drive API**

You are an expert Python developer. Based on the existing project structure and code from the previous prompts (auto_slide_generator project with FastAPI, python-pptx, Gemini API, etc.), add two new features without changing the existing structure, endpoints, or code—ensure no errors or breaks in current functionality. Only add new files, endpoints, and dependencies as needed. The project remains API-only, no frontend changes.

### New Feature 1: Google Login API (Separate Endpoint for OAuth)
- Create a new API for Google login to authenticate users and grant access to their Google Drive.
- Use OAuth2 flow with google-auth-oauthlib and google-api-python-client.
- Endpoint: GET /auth/google (to initiate login, return redirect URL for FE to handle).
- Endpoint: GET /auth/google/callback (handle redirect from Google, exchange code for token, store token in session or return to FE).
- Scopes: Include 'https://www.googleapis.com/auth/drive.file' for Drive access.
- Store user tokens securely (e.g., in-memory or add a simple dict for demo; no DB yet).
- FE will have a button to call /auth/google, redirect user to Google login, then callback to BE, and BE returns access token or success.

### New Feature 2: Upload PPTX to Google Drive API
- Create a new API to upload the generated PPTX directly to the user's Google Drive.
- Endpoint: POST /upload-to-drive
  - Input: JSON body with { "pptx_data": bytes (from memory, but since API, perhaps generate PPTX first via existing /generate-presentation then pass file_id or integrate), "folder_id": str (optional Google Drive folder), "access_token": str (from login) }.
  - Logic: Generate PPTX in memory using io.BytesIO (prs.save(stream); stream.seek(0)).
  - Use google-api-python-client to upload: Create MediaIoBaseUpload from stream, drive_service.files().create(body=metadata, media_body=upload, fields='id').execute().
  - Metadata: {'name': 'presentation.pptx', 'parents': [folder_id if provided]}.
  - Return: JSON { "status": "success", "drive_link": str (e.g., https://drive.google.com/file/d/{file_id}/view) }.
- Integrate with existing pptx_builder: Modify build_pptx to optionally return BytesIO stream instead of saving to disk (add param return_stream=True).
- Auth: Require access_token in header or body, validate with Google API.

### Updates to Project Structure
- Add new dependencies to requirements.txt: google-api-python-client, google-auth, google-auth-oauthlib.
- **app/main.py**: Add new endpoints /auth/google and /auth/google/callback for login, /upload-to-drive for upload.
- **app/services/google_auth.py** (new file): Functions for OAuth flow (get_auth_url, handle_callback).
- **app/services/drive_uploader.py** (new file): Function upload_to_drive(stream: BytesIO, access_token: str, file_name: str, folder_id: str = None) → str (drive_link).
- **app/schemas.py**: Add GoogleLoginResponse (redirect_url), UploadInput (pptx_data or file_id, folder_id, access_token), UploadResponse (drive_link).
- **app/services/pptx_builder.py**: Update build_pptx to support return_stream: if return_stream, use stream = io.BytesIO(); prs.save(stream); stream.seek(0); return stream.
- **.env**: Add GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI.
- **README.md**: Add sections for new endpoints, with setup for Google OAuth (console.cloud.google.com, enable Drive API, create credentials).

### Best Practices and Details
- Do not store tokens long-term; use for session only.
- Error handling: 401 for invalid token, 500 for upload fail.
- Ensure existing endpoints unchanged; new features optional.
- Test: Describe curl examples in README.
- Keep code modular, with comments.

Implement this update now, generating/updating code file by file without altering existing logic.