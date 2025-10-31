import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useWebSocket } from '../contexts/WebSocketContext'
import toast from 'react-hot-toast'
import * as filesApi from '../api/files'
import Navbar from '../components/Navbar'
import FileUpload from '../components/FileUpload'
import FileList from '../components/FileList'
import FileDetailModal from '../components/FileDetailModal'

export default function Dashboard() {
  const { user } = useAuth()
  const { lastMessage } = useWebSocket()
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedFile, setSelectedFile] = useState(null)
  const [showModal, setShowModal] = useState(false)
  const navigate = useNavigate()

  const loadFiles = async () => {
    try {
      const data = await filesApi.getFiles(user?.is_admin)
      setFiles(data)
    } catch (error) {
      toast.error('Failed to load files')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadFiles()
  }, [])

  useEffect(() => {
    if (lastMessage) {
      loadFiles()
    }
  }, [lastMessage])

  const handleFileClick = (file) => {
    setSelectedFile(file)
    setShowModal(true)
  }

  const handleUploadComplete = () => {
    loadFiles()
  }

  const handleFileAction = () => {
    setShowModal(false)
    loadFiles()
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
          onClose={() => setShowModal(false)}
          onAction={handleFileAction}
        />
      )}
    </div>
  )
}
