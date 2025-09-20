You are an expert Python developer. Based on the existing project structure and code from the previous prompts (auto_slide_generator project with FastAPI, python-pptx, Gemini API, Google auth, etc.), add two new features for saving and retrieving user drafts without changing the existing structure, endpoints, or code—ensure no errors or breaks in current functionality. Only add new files, endpoints, and dependencies as needed. The project remains API-only.
New Feature Overview: Draft Management

Add endpoints to save/update and retrieve user drafts based on email. Drafts are simple text content (e.g., outlines) stored in MySQL DB.
Use MySQL for storage: Configure connection from .env (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT=3306).
Table: 'drafts' with columns: email (VARCHAR(255) PRIMARY KEY NOT NULL), content (TEXT), created_at (TIMESTAMP DEFAULT CURRENT_TIMESTAMP), updated_at (TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP).
Logic: For POST, insert if not exist, update content if exist. For GET, fetch by email or return empty if not found.

New Endpoints

POST /api/draft: Save or update draft.

Input: JSON { "email": str (required), "content": str (required) }.
Output: JSON { "status": "success", "message": "Draft saved successfully" } or error.


GET /api/draft: Retrieve draft.

Query param: ?email=str (required).
Output: JSON { "email": str, "content": str, "created_at": str (ISO format), "updated_at": str (ISO format) } or empty content if not found.



Updates to Project Structure

Add new dependencies to requirements.txt: mysql-connector-python (for MySQL connection).
app/main.py: Add new endpoints /api/draft (POST and GET), import new service functions.
app/services/draft_service.py (new file): Functions to connect DB, create table if not exists, save_draft(email, content), get_draft(email).
app/schemas.py: Add DraftInput (email: str, content: str), DraftResponse (email: str, content: str = "", created_at: str = "", updated_at: str = "").
.env: Add DB_HOST=localhost, DB_USER=root, DB_PASSWORD=yourpass, DB_NAME=auto_slide_db, DB_PORT=3306.
README.md: Add section for new endpoints, with curl examples and DB setup (e.g., create database auto_slide_db).

Detailed Implementation Steps

DB Configuration and Service (app/services/draft_service.py):

Use mysql.connector to connect (from dotenv load env).
Function: init_db() – Create connection, create table 'drafts' if not exists with schema: CREATE TABLE IF NOT EXISTS drafts (email VARCHAR(255) PRIMARY KEY NOT NULL, content TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP).
Function: save_draft(email: str, content: str) – INSERT INTO drafts (email, content) VALUES (%s, %s) ON DUPLICATE KEY UPDATE content=VALUES(content).
Function: get_draft(email: str) → dict or None – SELECT email, content, created_at, updated_at FROM drafts WHERE email=%s; Format timestamps to ISO (e.g., datetime.strftime('%Y-%m-%dT%H:%M:%SZ')).
Handle errors: Raise HTTPException on fail.


Schemas Update (app/schemas.py):

class DraftInput(BaseModel): email: EmailStr, content: str.
class DraftResponse(BaseModel): email: str, content: str = "", created_at: str = "", updated_at: str = "".


Main API Update (app/main.py):

@app.post("/api/draft")
async def save_draft(input: DraftInput):
draft_service.save_draft(input.email, input.content)
return {"status": "success", "message": "Draft saved successfully"}
@app.get("/api/draft")
async def get_draft(email: str = Query(...)):
draft = draft_service.get_draft(email)
if draft:
return DraftResponse(**draft)
return DraftResponse(email=email, content="", created_at="", updated_at="")


App Startup (app/main.py):

Add @app.on_event("startup") async def startup_event(): draft_service.init_db()  # Create table on start.


README.md Update:

New section: "Draft Management Endpoints"

POST example: curl -X POST http://localhost:8000/api/draft -H "Content-Type: application/json" -d '{"email": "user@gmail.com", "content": "Xin chào\n- Ý 1\n- Ý 2"}'
GET example: curl http://localhost:8000/api/draft?email=user@gmail.com
DB Setup: Create MySQL DB 'auto_slide_db', configure .env.





Best Practices

Use parameterized queries to prevent SQL injection.
No auth yet—assume email is unique identifier.
Keep existing features unchanged; new services isolated.
Test: Ensure DB ops work, handle no draft case with empty fields, verify timestamp formats.

Implement this update now, generating/updating code file by file without altering existing logic.