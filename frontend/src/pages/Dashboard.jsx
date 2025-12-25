import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useWebSocket } from '../contexts/WebSocketContext'
import toast from 'react-hot-toast'
import * as filesApi from '../api/files'
import * as sharingApi from '../api/sharing'
import Navbar from '../components/Navbar'
import FileUpload from '../components/FileUpload'
import FileList from '../components/FileList'
import FileDetailModal from '../components/FileDetailModal'
import FolderList from '../components/FolderList'
import * as foldersApi from '../api/folders'

export default function Dashboard() {
  const { user } = useAuth()
  const { lastMessage } = useWebSocket()
  const [files, setFiles] = useState([])
  const [query, setQuery] = useState('')
  const [folderId, setFolderId] = useState(null)
  const [folders, setFolders] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedFile, setSelectedFile] = useState(null)
  const [showModal, setShowModal] = useState(false)
  const [viewMode, setViewMode] = useState('my-files') // 'my-files' or 'shared'
  const navigate = useNavigate()

  const loadFiles = async () => {
    try {
      setLoading(true)
      let data
      if (viewMode === 'shared') {
        // Load shared files
        data = await sharingApi.getSharedWithMe()
        // Apply folder filter if needed
        if (folderId) {
          data = data.filter(f => f.folder_id === folderId)
        }
        // Apply search filter if needed
        if (query) {
          const queryLower = query.toLowerCase()
          data = data.filter(f => f.original_filename.toLowerCase().includes(queryLower))
        }
      } else {
        // Load user's own files
        data = query
          ? await filesApi.searchFiles({ q: query, folderId })
          : await filesApi.getFiles({ allFiles: !!user?.is_admin, folderId })
      }
      setFiles(data)
    } catch (error) {
      toast.error('Failed to load files')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadFiles()
  }, [query, folderId, viewMode])

  useEffect(() => {
    if (lastMessage) {
      loadFiles()
    }
  }, [lastMessage])

  useEffect(() => {
    const loadFolders = async () => {
      try {
        const data = await foldersApi.listFolders({})
        setFolders(data)
      } catch {}
    }
    loadFolders()
  }, [])

  const handleFileClick = (file) => {
    try {
      // Ensure file has required properties
      if (!file || !file.id) {
        console.error('Invalid file data:', file)
        toast.error('Invalid file data')
        return
      }
      console.log('Opening file:', file.id, file.original_filename)
      setSelectedFile(file)
      setShowModal(true)
    } catch (error) {
      console.error('Error opening file:', error)
      toast.error('Failed to open file')
    }
  }

  const handleUploadComplete = () => {
    loadFiles()
  }

  const handleFileAction = () => {
    setShowModal(false)
    setSelectedFile(null) // Clear selected file
    loadFiles() // Refresh file list
  }
  
  const handleModalClose = () => {
    setShowModal(false)
    setSelectedFile(null) // Clear selected file when modal closes
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">File Dashboard</h1>
          <p className="mt-2 text-sm text-gray-600">
            Upload, manage, and lock your files with version control
          </p>
        </div>

        <div className="flex items-center gap-4 mb-6">
          <div className="flex gap-2">
            <button
              onClick={() => setViewMode('my-files')}
              className={`px-4 py-2 rounded-md text-sm font-medium ${
                viewMode === 'my-files'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              My Files
            </button>
            <button
              onClick={() => setViewMode('shared')}
              className={`px-4 py-2 rounded-md text-sm font-medium ${
                viewMode === 'shared'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Shared with Me
            </button>
          </div>
          <input
            type="text"
            placeholder="Search files..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="border border-gray-300 rounded px-3 py-2 w-full max-w-md"
          />
          <select
            className="border border-gray-300 rounded px-3 py-2"
            value={folderId || ''}
            onChange={(e) => setFolderId(e.target.value || null)}
          >
            <option value="">All folders</option>
            {folders.map((f) => (
              <option key={f.id} value={f.id}>{f.name}</option>
            ))}
          </select>
        </div>

        <FolderList onFolderSelect={setFolderId} selectedFolderId={folderId} />

        <FileUpload onUploadComplete={handleUploadComplete} />

        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading files...</p>
          </div>
        ) : (
          <FileList files={files} onFileClick={handleFileClick} />
        )}
      </div>

      {showModal && selectedFile && (
        <FileDetailModal
          file={selectedFile}
          onClose={() => {
            setShowModal(false)
            setSelectedFile(null)
          }}
          onAction={handleFileAction}
        />
      )}
    </div>
  )
}
