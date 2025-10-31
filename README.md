# Enhanced Cloud Storage: File Locking and Performance Optimization

A production-ready full-stack web application for cloud file storage with advanced features including file locking, versioning, performance optimization, and real-time updates.

## 🎯 Features

### Core Functionality
- **JWT Authentication**: Secure signup/login with bcrypt password hashing
- **File Management**: Upload, download, and delete files with metadata tracking
- **File Locking**: Exclusive file locking with Redis-like TTL and automatic expiration
- **File Versioning**: Track version history and restore previous versions
- **Performance Optimization**: In-memory caching, gzip compression, chunked uploads
- **Real-time Updates**: WebSocket notifications for lock events and upload progress
- **Role-Based Access**: Admin and user roles with granular permissions
- **Metrics Dashboard**: Real-time cache hit ratio, active locks, and throughput stats

### Advanced Features
- Drag-and-drop file upload with progress bars
- Automatic lock expiration and cleanup
- Lock conflict detection and resolution
- File compression toggle
- Admin force-unlock capability
- Version restore functionality
- Responsive UI with Tailwind CSS

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + Vite)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │  Login   │  │Dashboard │  │ Metrics  │  │WebSocket │    │
│  │  Signup  │  │  Files   │  │  Stats   │  │ Client   │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘    │
│         │              │              │             │        │
│         └──────────────┴──────────────┴─────────────┘        │
│                          │                                   │
│                    API Client (Axios)                        │
└──────────────────────────│───────────────────────────────────┘
                           │ HTTP/WebSocket
┌──────────────────────────│───────────────────────────────────┐
│                    Backend (FastAPI)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │   Auth   │  │  Files   │  │  Locks   │  │ Metrics  │    │
│  │ Router   │  │ Router   │  │ Router   │  │ Router   │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
│       │             │              │             │           │
│  ┌────┴─────┐  ┌────┴─────┐  ┌────┴─────┐  ┌────┴─────┐    │
│  │   User   │  │ Storage  │  │   Lock   │  │  Cache   │    │
│  │ Service  │  │ Service  │  │ Service  │  │ Service  │    │
│  └──────────┘  └────┬─────┘  └──────────┘  └──────────┘    │
│                     │                                        │
│              ┌──────┴──────┐                                 │
│              │ Filesystem  │                                 │
│              │   Storage   │                                 │
│              └─────────────┘                                 │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Tech Stack

### Backend
- **Framework**: FastAPI (Python async)
- **Server**: Uvicorn (ASGI)
- **Authentication**: JWT (PyJWT / python-jose)
- **Password Hashing**: bcrypt / passlib
- **File I/O**: aiofiles (async)
- **WebSocket**: Native WebSocket support
- **Testing**: Pytest + pytest-asyncio

### Frontend
- **Framework**: React 18
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Routing**: React Router
- **HTTP Client**: Axios
- **Notifications**: React Hot Toast
- **WebSocket**: Native WebSocket API

### Storage & Caching
- **File Storage**: Local filesystem (easily swappable with MinIO/S3)
- **Lock System**: In-memory with TTL (Redis-compatible interface)
- **Metadata Cache**: In-memory LRU cache with automatic invalidation

## 📁 Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application entry point
│   │   ├── core/
│   │   │   ├── config.py        # Application settings
│   │   │   └── security.py      # JWT and password hashing
│   │   ├── models/
│   │   │   ├── user.py          # User data model
│   │   │   └── file.py          # File, lock, and version models
│   │   ├── schemas/
│   │   │   ├── user.py          # Pydantic schemas for auth
│   │   │   └── file.py          # Pydantic schemas for files
│   │   ├── services/
│   │   │   ├── user_service.py      # User management logic
│   │   │   ├── storage_service.py   # File storage logic
│   │   │   ├── lock_service.py      # File locking logic
│   │   │   ├── cache_service.py     # Caching logic
│   │   │   └── websocket_service.py # WebSocket management
│   │   └── routers/
│   │       ├── auth.py          # Authentication endpoints
│   │       ├── files.py         # File management endpoints
│   │       ├── locks.py         # Lock management endpoints
│   │       ├── metrics.py       # Metrics endpoints
│   │       └── websocket.py     # WebSocket endpoints
│   ├── tests/
│   │   ├── test_auth.py         # Authentication tests
│   │   ├── test_files.py        # File operation tests
│   │   └── test_locks.py        # Lock mechanism tests
│   └── requirements.txt         # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── main.jsx             # React entry point
│   │   ├── App.jsx              # Main application component
│   │   ├── api/
│   │   │   ├── client.js        # Axios client configuration
│   │   │   ├── auth.js          # Auth API calls
│   │   │   ├── files.js         # File API calls
│   │   │   ├── locks.js         # Lock API calls
│   │   │   └── metrics.js       # Metrics API calls
│   │   ├── contexts/
│   │   │   ├── AuthContext.jsx      # Authentication context
│   │   │   └── WebSocketContext.jsx # WebSocket context
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx        # Login page
│   │   │   ├── SignupPage.jsx       # Signup page
│   │   │   ├── Dashboard.jsx        # File dashboard
│   │   │   └── MetricsPage.jsx      # Metrics dashboard
│   │   └── components/
│   │       ├── Navbar.jsx           # Navigation bar
│   │       ├── FileUpload.jsx       # File upload component
│   │       ├── FileList.jsx         # File list component
│   │       └── FileDetailModal.jsx  # File detail modal
│   └── package.json             # Node.js dependencies
├── storage/
│   ├── files/                   # Uploaded files
│   └── versions/                # File versions
├── .env.example                 # Environment variables template
└── README.md                    # This file
```

## 🚀 Setup and Installation

### Prerequisites
- Python 3.11+
- Node.js 20+
- Git

### 1. Clone the Repository
```bash
git clone <repository-url>
cd enhanced-cloud-storage
```

### 2. Environment Configuration
```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Backend Setup
```bash
cd backend
pip install -r requirements.txt
```

### 4. Frontend Setup
```bash
cd frontend
npm install
```

### 5. Run the Application

In one terminal (Backend):
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In another terminal (Frontend):
```bash
cd frontend
npm run dev
```

Access the application at: http://localhost:5000

### Default Credentials
- Email: `admin@example.com`
- Password: `admin123`

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Run All Tests
```bash
pytest backend/tests/ -v --cov=backend/app
```

## 📊 API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Key Endpoints

#### Authentication
- `POST /auth/signup` - Create new account
- `POST /auth/login` - Login and get JWT token
- `POST /auth/logout` - Logout (client-side)

#### Files
- `GET /files/` - List all files
- `POST /files/upload` - Upload a file
- `GET /files/{file_id}` - Get file metadata
- `GET /files/{file_id}/download` - Download file
- `DELETE /files/{file_id}` - Delete file
- `GET /files/{file_id}/versions` - List file versions
- `POST /files/{file_id}/versions` - Create new version
- `POST /files/{file_id}/versions/{version_number}/restore` - Restore version

#### Locks
- `POST /locks/acquire` - Acquire file lock
- `POST /locks/release` - Release file lock
- `POST /locks/force-release` - Force release (admin only)
- `GET /locks/` - List all active locks
- `GET /locks/{file_id}` - Get lock status for file

#### Metrics
- `GET /metrics/` - Get performance metrics

#### WebSocket
- `WS /ws?token={jwt_token}` - WebSocket connection for real-time updates

## 🔒 File Locking System

### How It Works

1. **Lock Acquisition**: User requests a lock on a file via `POST /locks/acquire`
2. **TTL Management**: Lock automatically expires after 5 minutes (configurable)
3. **Conflict Detection**: If another user holds the lock, request is rejected with 423 status
4. **Auto-Expiration**: Background cleanup task removes expired locks every 60 seconds
5. **Force Unlock**: Admins can force-release any lock
6. **Real-time Notifications**: WebSocket broadcasts lock events to all connected clients

### Lock States

- **Available**: File is not locked, any authorized user can acquire
- **Locked**: File is locked by a user, operations restricted to lock holder
- **Expired**: Lock TTL exceeded, automatically removed by cleanup task

### Use Cases

- **Editing**: Lock file before editing to prevent conflicts
- **Version Control**: Lock required to create new version or restore previous version
- **Deletion**: Can only delete unlocked files or files locked by you

## ⚡ Performance Optimization

### Caching Strategy

- **LRU Cache**: In-memory cache with configurable max size (default: 1000 entries)
- **TTL**: Cache entries expire after 60 seconds (configurable)
- **Invalidation**: Automatic cache invalidation on file updates
- **Hit Ratio Tracking**: Real-time cache hit/miss statistics

### File Upload Optimization

- **Chunked Uploads**: Files uploaded in chunks for better memory management
- **Compression**: Optional gzip compression (toggle in UI)
- **Progress Tracking**: Real-time upload progress via WebSocket
- **Async I/O**: Non-blocking file operations with aiofiles

### Metrics Tracked

- Cache hit ratio and total hits/misses
- Active locks count
- Total files and storage used
- Upload throughput (MB/s)

## 🌐 Deployment

### Production Considerations

The application is designed to easily swap in production services:

1. **Database**: Replace in-memory storage with PostgreSQL
   ```python
   # Set DATABASE_URL in .env
   DATABASE_URL=postgresql://user:pass@localhost:5432/files_db
   ```

2. **Redis**: Replace in-memory locking with Redis
   ```python
   # Set REDIS_URL in .env
   REDIS_URL=redis://localhost:6379
   ```

3. **Object Storage**: Replace filesystem with MinIO or AWS S3
   ```python
   # Set in .env
   STORAGE_BACKEND=s3
   AWS_S3_BUCKET=your-bucket
   AWS_REGION=us-east-1
   ```

### Environment Variables

See `.env.example` for all configuration options including:
- JWT secret and expiration
- CORS origins
- Storage paths
- Lock TTL settings
- Cache configuration
- File upload limits

## 🛠 Development

### Code Quality

- **Backend**: black, isort for Python formatting
- **Frontend**: ESLint, Prettier for JavaScript formatting

### Architecture Patterns

- **Backend**: Service layer pattern, dependency injection
- **Frontend**: Context API for state management, component composition
- **API**: RESTful design with OpenAPI documentation
- **Real-time**: WebSocket for bidirectional communication

## 📝 License

This project is for demonstration purposes.

## 🤝 Contributing

This is a demonstration project. For production use, consider:
- Implementing proper database migrations (Alembic)
- Adding comprehensive integration tests
- Setting up CI/CD pipelines
- Implementing rate limiting
- Adding audit logging
- Enhancing security headers
- Setting up monitoring and alerting

## 📞 Support

For issues and questions, please refer to the API documentation at `/docs` when the application is running.

---

**Built with ❤️ using FastAPI and React**
