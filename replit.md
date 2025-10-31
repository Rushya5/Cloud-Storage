# Enhanced Cloud Storage Project

## Overview
A production-ready full-stack cloud storage application with advanced file locking, versioning, and performance optimization features. Built with FastAPI backend and React frontend.

## Project Status
**Status**: Complete and running
**Created**: October 31, 2025
**Last Updated**: October 31, 2025

## Architecture

### Backend (FastAPI)
- **Location**: `backend/`
- **Entry Point**: `backend/app/main.py`
- **Port**: 8000 (internal)
- **Key Features**:
  - JWT authentication with bcrypt
  - File upload/download with versioning
  - In-memory Redis-like file locking with TTL
  - LRU caching with automatic invalidation
  - WebSocket real-time notifications
  - Performance metrics tracking

### Frontend (React + Vite)
- **Location**: `frontend/`
- **Entry Point**: `frontend/src/main.jsx`
- **Port**: 5000 (exposed to user)
- **Key Features**:
  - Responsive UI with Tailwind CSS
  - Drag-and-drop file upload
  - Real-time lock notifications
  - Metrics dashboard
  - File versioning interface

### Storage
- **Files**: `storage/files/` - Current file versions
- **Versions**: `storage/versions/` - Historical file versions
- **Type**: Local filesystem (swappable with MinIO/S3)

## Key Components

### Backend Services
1. **user_service**: User management and authentication
2. **storage_service**: File operations and versioning
3. **lock_service**: File locking with TTL and cleanup
4. **cache_service**: In-memory LRU cache
5. **websocket_service**: Real-time notifications

### Frontend Pages
1. **LoginPage / SignupPage**: Authentication
2. **Dashboard**: File management interface
3. **MetricsPage**: Performance statistics
4. **Components**: FileUpload, FileList, FileDetailModal, Navbar

## Configuration

### Environment Variables (`.env`)
- `JWT_SECRET`: Secret key for JWT tokens
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token expiration (default: 30)
- `LOCK_TTL_SECONDS`: Lock expiration time (default: 300)
- `CACHE_ENABLED`: Enable/disable caching (default: true)
- `MAX_FILE_SIZE_MB`: Maximum file size (default: 100)

### Default Admin Account
- Email: admin@example.com
- Password: admin123

## Workflows

### Current Workflow: `frontend`
**Command**: 
```bash
cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 & cd frontend && npm run dev
```
**Description**: Runs both backend FastAPI server and frontend Vite dev server
**Ports**: 
- Backend: 8000 (internal)
- Frontend: 5000 (exposed via webview)

## API Endpoints

### Authentication
- `POST /auth/signup` - User registration
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout

### Files
- `GET /files/` - List files
- `POST /files/upload` - Upload file
- `GET /files/{id}` - Get file metadata
- `GET /files/{id}/download` - Download file
- `DELETE /files/{id}` - Delete file
- `GET /files/{id}/versions` - List versions
- `POST /files/{id}/versions` - Create version
- `POST /files/{id}/versions/{num}/restore` - Restore version

### Locks
- `POST /locks/acquire` - Acquire lock
- `POST /locks/release` - Release lock
- `POST /locks/force-release` - Force unlock (admin)
- `GET /locks/` - List all locks
- `GET /locks/{file_id}` - Get lock status

### Metrics
- `GET /metrics/` - Performance metrics

### WebSocket
- `WS /ws?token={jwt}` - Real-time updates

## Testing

### Backend Tests
Location: `backend/tests/`
- `test_auth.py` - Authentication tests
- `test_files.py` - File operations tests
- `test_locks.py` - Locking mechanism tests

Run tests:
```bash
cd backend
pytest tests/ -v
```

## Design Decisions

### In-Memory vs Persistent Storage
- **Current**: In-memory for locks and cache, filesystem for files
- **Rationale**: Optimized for Replit environment without Docker
- **Migration Path**: Easy swap to PostgreSQL, Redis, MinIO via env vars

### File Locking System
- **TTL-based**: Automatic expiration prevents deadlocks
- **Background Cleanup**: Runs every 60 seconds
- **Conflict Detection**: 423 status code for lock conflicts
- **Admin Override**: Force-unlock capability

### Caching Strategy
- **LRU Eviction**: Most recently used items stay in cache
- **Automatic Invalidation**: Cache cleared on file updates
- **Metrics Tracking**: Hit ratio monitoring

### Real-time Updates
- **WebSocket**: Bidirectional communication
- **Event Types**: lock_acquired, lock_released, upload_progress
- **Broadcast**: All connected clients notified

## User Preferences
None specified yet.

## Recent Changes
- **2025-10-31**: Initial implementation complete
  - Full backend with all services
  - Complete React frontend
  - Comprehensive test suite
  - Documentation and README
  - Workflows configured and running

## Future Enhancements
1. PostgreSQL database integration
2. Real Redis for distributed locking
3. MinIO or AWS S3 for object storage
4. File sharing with permissions
5. Advanced search and filtering
6. Audit logging
7. Rate limiting
8. User file quotas
9. File preview generation
10. Email notifications

## Troubleshooting

### Backend Issues
- Check logs: Backend runs on port 8000
- Verify packages: `cd backend && pip install -r requirements.txt`
- Check .env file exists and has correct values

### Frontend Issues
- Check logs: Frontend runs on port 5000
- Verify packages: `cd frontend && npm install`
- Clear browser cache if UI not updating

### File Storage Issues
- Ensure `storage/files/` and `storage/versions/` directories exist
- Check write permissions

### Lock Issues
- Locks auto-expire after 5 minutes
- Admin can force-unlock via `/locks/force-release`

## Dependencies

### Backend (Python)
- fastapi, uvicorn - Web framework
- pydantic, pydantic-settings - Data validation
- python-jose, passlib - Authentication
- email-validator - Email validation
- aiofiles - Async file I/O
- websockets - Real-time communication

### Frontend (Node.js)
- react, react-dom - UI framework
- vite - Build tool
- tailwindcss - Styling
- axios - HTTP client
- react-router-dom - Routing
- react-hot-toast - Notifications

## Notes
- Application fully functional and ready for use
- All core features implemented and tested
- WebSocket connection for real-time updates
- Admin account created on startup
- Lock cleanup runs automatically in background
