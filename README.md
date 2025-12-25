Website - https://cloud-storage-sable.vercel.app/

# Enhanced Cloud Storage

A production-ready full-stack web application for cloud file storage with advanced features including file locking, versioning, sharing, real-time updates, and AWS S3 integration.

## 🎯 Features

### Core Functionality
- **JWT Authentication** - Secure signup/login with bcrypt password hashing
- **File Management** - Upload, download, delete, and organize files
- **File Locking** - Exclusive file locking with password protection and custom duration
- **File Versioning** - Track version history and restore previous versions
- **File Sharing** - Share files with specific users or public links (read/write permissions)
- **Folders** - Organize files in folders with folder-level locking
- **Real-time Updates** - WebSocket notifications for lock events and upload progress
- **Role-Based Access** - Admin and user roles with granular permissions

### Advanced Features
- **Office Document Preview** - View PPT, Word, Excel files using Google Docs Viewer
- **File Tags** - Organize files with custom tags and colors
- **Comments & Mentions** - Add comments to files with @mentions
- **Activity Feed** - Track all user actions (upload, delete, share, comment)
- **Favorites** - Mark files as favorites for quick access
- **Storage Quotas** - Per-user storage limits and usage tracking
- **2FA (Admin Only)** - Two-factor authentication for admin accounts
- **Write Passkeys** - Admin-managed passkeys for file write operations
- **Antivirus Scanning** - ClamAV integration for file scanning (optional)
- **Email Integration** - Email verification and password reset (optional)
- **S3/MinIO Storage** - AWS S3 or MinIO object storage support
- **PostgreSQL Database** - Optional database backend
- **Redis Caching** - Optional Redis for distributed caching and locking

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
│              │   or S3     │                                 │
│              └─────────────┘                                 │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Tech Stack

### Backend
- **Framework**: FastAPI (Python async)
- **Server**: Uvicorn (ASGI)
- **Authentication**: JWT (PyJWT / python-jose)
- **Password Hashing**: bcrypt / passlib
- **Database**: PostgreSQL (optional, via SQLAlchemy)
- **Caching**: Redis (optional)
- **Storage**: Local filesystem or AWS S3/MinIO
- **Email**: FastAPI-Mail (optional)
- **2FA**: pyotp, qrcode
- **Testing**: Pytest + pytest-asyncio

### Frontend
- **Framework**: React 18
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Routing**: React Router
- **HTTP Client**: Axios
- **Notifications**: React Hot Toast
- **WebSocket**: Native WebSocket API

## 🚀 Quick Start

### Prerequisites
- Python 3.11+ (3.13 recommended)
- Node.js 20+ and npm
- Virtual environment (optional but recommended)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd CloudStorageFiles
   ```

2. **Set up Python environment**
   ```bash
   # Create virtual environment (if not exists)
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   
   # Install backend dependencies
   cd backend
   pip install -r requirements.txt
   ```

3. **Set up frontend**
   ```bash
   cd frontend
   npm install
   ```

4. **Configure environment variables**
   
   Create `backend/.env`:
   ```env
   JWT_SECRET=your-super-secret-jwt-key-change-in-production
   ADMIN_EMAIL=admin@example.com
   ADMIN_PASSWORD=admin123
   BACKEND_CORS_ORIGINS=http://localhost:5173,http://localhost:5000
   ```

   Create `frontend/.env` (optional, for custom API URL):
   ```env
   VITE_API_URL=http://localhost:8000
   ```

### Running the Application

**Terminal 1 - Backend:**
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

**Access the application:**
- Frontend: http://localhost:5000 (or the port shown in terminal)
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Default Login Credentials
- **Email**: `admin@example.com`
- **Password**: `admin123`

## 📋 Configuration

### Environment Variables

**Backend (`backend/.env`):**
```env
# JWT Configuration
JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Admin User
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=admin123

# CORS
BACKEND_CORS_ORIGINS=http://localhost:5173,http://localhost:5000

# Storage Backend: filesystem, s3, or minio
STORAGE_BACKEND=filesystem
STORAGE_PATH=./storage/files
VERSIONS_PATH=./storage/versions

# Database (optional)
USE_DATABASE=false
DATABASE_URL=postgresql://user:pass@localhost:5432/dbname

# Redis (optional)
USE_REDIS=false
REDIS_URL=redis://localhost:6379

# AWS S3 (optional)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
AWS_S3_BUCKET=your-bucket-name
AWS_S3_ENDPOINT_URL=  # Leave empty for AWS S3, or use http://localhost:9000 for MinIO
AWS_S3_USE_SSL=true

# Email (optional)
MAIL_ENABLED=false
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_FROM=your-email@gmail.com
MAIL_PORT=587
MAIL_SERVER=smtp.gmail.com

# Antivirus (optional)
ANTIVIRUS_ENABLED=false
ANTIVIRUS_HOST=localhost
ANTIVIRUS_PORT=3310
```

**Frontend (`frontend/.env`):**
```env
VITE_API_URL=http://localhost:8000
```

## ☁️ AWS S3 Setup

### Step 1: Get AWS Credentials

1. **Create AWS Account**: https://aws.amazon.com
2. **Go to IAM Console**: https://console.aws.amazon.com/iam/
3. **Create IAM User**:
   - Click "Users" → "Add users"
   - Username: `cloud-storage-app`
   - Access type: **Programmatic access**
   - Attach policy: `AmazonS3FullAccess`
   - Save **Access Key ID** and **Secret Access Key**

### Step 2: Create S3 Bucket

1. **Go to S3 Console**: https://console.aws.amazon.com/s3/
2. **Create Bucket**:
   - Bucket name: `your-bucket-name` (must be globally unique)
   - Region: Choose your region (e.g., `us-east-1`)
   - Block Public Access: Keep enabled (we use presigned URLs)
   - Click "Create bucket"

### Step 3: Configure CORS

1. **Select your bucket** → **Permissions** tab
2. **Scroll to CORS** → **Edit**
3. **Paste this configuration**:
   ```json
   [
     {
       "AllowedHeaders": ["*"],
       "AllowedMethods": ["GET", "PUT", "POST", "DELETE", "HEAD"],
       "AllowedOrigins": [
         "http://localhost:5173",
         "http://localhost:5000",
         "http://172.29.5.222:5000"
       ],
       "ExposeHeaders": ["ETag"],
       "MaxAgeSeconds": 3000
     }
   ]
   ```
4. **Save changes**

### Step 4: Update Environment Variables

Update `backend/.env`:
```env
STORAGE_BACKEND=s3
AWS_ACCESS_KEY_ID=AKIA...  # Your Access Key ID
AWS_SECRET_ACCESS_KEY=...  # Your Secret Access Key
AWS_REGION=us-east-1       # Your bucket region
AWS_S3_BUCKET=your-bucket-name
AWS_S3_ENDPOINT_URL=       # Leave empty for AWS S3
AWS_S3_USE_SSL=true
```

### Step 5: Restart Backend

Restart your backend server. Files will now be stored in S3!

## 📊 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

#### Authentication
- `POST /auth/signup` - Create new account
- `POST /auth/login` - Login and get JWT token
- `POST /auth/login/2fa` - Login with 2FA code
- `POST /auth/logout` - Logout

#### Files
- `GET /files/` - List all files
- `POST /files/upload` - Upload a file
- `GET /files/{file_id}` - Get file metadata
- `GET /files/{file_id}/download` - Download file
- `GET /files/{file_id}/preview` - Preview file (Office docs)
- `DELETE /files/{file_id}` - Delete file
- `GET /files/{file_id}/versions` - List file versions
- `POST /files/{file_id}/versions` - Create new version

#### Locks
- `POST /locks/acquire` - Acquire file lock (with password and duration)
- `POST /locks/release` - Release file lock
- `POST /locks/force-release` - Force release (admin only)
- `GET /locks/{file_id}` - Get lock status

#### Sharing
- `POST /shares/` - Share file with user
- `GET /shares/shared-with-me` - Get files shared with me
- `DELETE /shares/{share_id}` - Remove share

#### Tags
- `GET /tags/` - List all tags
- `POST /tags/` - Create tag
- `POST /tags/files/{file_id}` - Add tags to file

#### Comments
- `GET /comments/files/{file_id}` - Get file comments
- `POST /comments/` - Add comment
- `PUT /comments/{comment_id}` - Update comment
- `DELETE /comments/{comment_id}` - Delete comment

#### WebSocket
- `WS /ws?token={jwt_token}` - WebSocket connection for real-time updates

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Run All Tests with Coverage
```bash
pytest backend/tests/ -v --cov=backend/app
```

## 🛠️ Troubleshooting

### Backend Issues

**Port already in use:**
```bash
# Kill process on port 8000 (macOS/Linux)
lsof -ti:8000 | xargs kill -9

# Or use a different port
uvicorn app.main:app --port 8001
```

**Import errors:**
```bash
# Make sure virtual environment is activated
source .venv/bin/activate
pip install -r backend/requirements.txt
```

**Database connection errors:**
- Check `DATABASE_URL` in `.env`
- Ensure PostgreSQL is running
- Verify database exists

### Frontend Issues

**Port already in use:**
- Frontend will automatically try the next available port
- Or change port in `package.json`: `"dev": "vite --port 5001"`

**Can't connect to backend:**
- Verify backend is running on port 8000
- Check `VITE_API_URL` in `frontend/.env`
- Check browser console for CORS errors
- Ensure backend is started with `--host 0.0.0.0` for network access

**Login fails:**
- Check backend logs for errors
- Verify admin user exists (should be created on startup)
- Try default credentials: `admin@example.com` / `admin123`

### AWS S3 Issues

**Connection refused:**
- Verify `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are correct
- Check `AWS_REGION` matches your bucket region
- Ensure bucket name is correct

**CORS errors:**
- Update CORS configuration in S3 bucket
- Add your frontend URL to `AllowedOrigins`

## 📁 Project Structure

```
CloudStorageFiles/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── core/                # Configuration and security
│   │   ├── models/              # Data models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # Business logic
│   │   ├── routers/             # API endpoints
│   │   └── db/                  # Database models and repositories
│   ├── tests/                   # Test files
│   ├── migrations/              # Alembic migrations
│   └── requirements.txt         # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── api/                 # API client functions
│   │   ├── components/          # React components
│   │   ├── contexts/            # React contexts
│   │   └── pages/               # Page components
│   └── package.json             # Node.js dependencies
├── storage/                     # File storage (created automatically)
│   ├── files/                   # Uploaded files
│   └── versions/                # File versions
└── README.md                    # This file
```

## 🚢 Deployment

### Production Considerations

1. **Environment Variables**: Set all required environment variables
2. **Database**: Use PostgreSQL instead of in-memory storage
3. **Redis**: Use Redis for distributed caching and locking
4. **Storage**: Use AWS S3 or MinIO for object storage
5. **HTTPS**: Use HTTPS in production
6. **CORS**: Update CORS origins to production domains
7. **JWT Secret**: Use a strong, random JWT secret
8. **Rate Limiting**: Enable rate limiting for API endpoints

### Docker Deployment

Use the provided `docker-compose.yml`:
```bash
docker-compose up -d
```

## 📝 License

This project is for demonstration purposes.

## 🤝 Contributing

This is a demonstration project. For production use, consider:
- Implementing comprehensive error handling
- Adding more integration tests
- Setting up CI/CD pipelines
- Implementing rate limiting
- Adding audit logging
- Enhancing security headers
- Setting up monitoring and alerting

---

**Built with ❤️ using FastAPI and React**
