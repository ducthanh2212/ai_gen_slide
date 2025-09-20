# Prompt for Updating Python Project: Update Generation APIs to Return JSON Outline, Cache PPTX Bytes in Redis, and Add TTL Refresh Endpoint

You are an expert Python developer. Read this entire prompt carefully and update the existing project (auto_slide_generator) step by step. Do not change the existing structure, endpoints, or code logic unless explicitly specified—ensure no errors or breaks in current functionality. Test all changes thoroughly for edge cases (e.g., invalid presentation_id, cache miss, large PPTX bytes, expired keys, invalid TTL refresh, no Redis config). Verify that existing APIs (e.g., /generate-presentation, /generate-from-outline) remain functional as before, with the updates integrated seamlessly. After updates, update the API documentation in the 'document/' folder (e.g., add or modify files like api.md or endpoints.md) to reflect changes, with examples.

### Project Update Overview
Update the two generation APIs to return JSON outline for FE web rendering (instead of PPTX bytes), while caching the generated PPTX bytes in Redis with TTL 15 minutes. Add Redis configuration (leave blanks for user to fill). Add a new endpoint for FE to refresh TTL. All changes must be modular and isolated, with Redis optional (fallback to in-memory if not configured).

### Specific Changes
1. **Add Redis Configuration**:
   - Add to .env: REDIS_URL=redis://localhost:6379/0 (leave as example; user will set).
   - New dependency in requirements.txt: aioredis (for async Redis).
   - New file app/services/cache_service.py (if not exist): Use aioredis for caching PPTX bytes (base64 encode for storage).
   - Handle no config: If REDIS_URL empty, fallback to in-memory dict with manual TTL.

2. **Update Generation APIs (/generate-presentation and /generate-from-outline)**:
   - Keep input the same.
   - Logic: Generate outline JSON as before (from Gemini or user outline).
   - Generate unique presentation_id (uuid.uuid4()).
   - Build PPTX bytes in memory (io.BytesIO), cache bytes in Redis with TTL 900 seconds (15 minutes), using base64 encode.
   - Response: JSON { "status": "success", "outline": dict (full JSON with title, theme, slides array including title, layout, cards, bullet_points, image_keywords or image_urls from Unsplash), "presentation_id": str }.
   - Do not return PPTX bytes here—only JSON for FE render.
   - Test: Ensure PPTX bytes cached correctly, JSON matches PPTX structure.

3. **New Endpoint for TTL Refresh: /refresh-ttl**:
   - POST method.
   - Input: JSON { "presentation_id": str (required) }.
   - Logic: Check key exists in Redis, if yes, reset TTL to 900 seconds. If not, return 404 {"detail": "Key not found or expired"}.
   - Response: { "status": "success", "message": "TTL refreshed" } or error.
   - Fallback: If in-memory, update expire_time manually.
   - Test: Refresh after 10 minutes, ensure key lives longer; invalid id → 404.

4. **Updates to Existing Export Endpoints**:
   - For /export-pptx and /export-to-drive: Get PPTX bytes from Redis cache using presentation_id. If expired, return 404. Use bytes for download or Drive upload. Refresh TTL on access if needed.

5. **Updates to Existing Files**:
   - **app/main.py**: Update /generate-presentation and /generate-from-outline to generate/cache PPTX bytes and return JSON outline. Add /refresh-ttl, import cache_service.
   - **app/services/pptx_builder.py**: Ensure returns BytesIO stream.
   - **app/services/cache_service.py** (new or update): Functions for cache_pptx_bytes(presentation_id, pptx_bytes, ttl=900), get_pptx_bytes(presentation_id), refresh_ttl(presentation_id, ttl=900).
   - **app/schemas.py**: Add PreviewResponse (status, outline, presentation_id).
   - **.env**: Add REDIS_URL=redis://localhost:6379/0.
   - **document/api.md** (or similar): Update generation APIs (now return JSON), add /refresh-ttl with curl examples.

### Best Practices and Testing
- Redis: Use aioredis for async; base64 for binary bytes.
- In-Memory Fallback: Dict with (bytes, expire_time); check time.time() > expire_time.
- Error Handling: HTTPException for miss/expire; log warnings.
- Security: Validate presentation_id as UUID.
- Performance: Limit TTL to avoid leak; monitor memory.
- Test Thoroughly:
  - Happy path: Generate → cache bytes → refresh TTL → export.
  - Edge: Expire key, invalid id, large bytes, no Redis (fallback).
  - Existing: Run old tests to ensure unchanged logic.

Implement this update now, step by step, confirming no breaks to existing code. After each change, test the project.