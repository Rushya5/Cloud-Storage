import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import Navbar from '../components/Navbar'
import FileList from '../components/FileList'
import FileDetailModal from '../components/FileDetailModal'
import * as favoritesApi from '../api/favorites'
import toast from 'react-hot-toast'

export default function FavoritesPage() {
  const { user } = useAuth()
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedFile, setSelectedFile] = useState(null)
  const [showModal, setShowModal] = useState(false)

  useEffect(() => {
    loadFavorites()
  }, [])

  const loadFavorites = async () => {
    setLoading(true)
    try {
      const data = await favoritesApi.getFavorites()
      setFiles(data)
    } catch (error) {
      toast.error('Failed to load favorites')
    } finally {
      setLoading(false)
    }
  }

  const handleFileClick = (file) => {
    setSelectedFile(file)
    setShowModal(true)
  }

  const handleFileAction = () => {
    setShowModal(false)
    loadFavorites()
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Favorites</h1>
          <p className="mt-2 text-sm text-gray-600">Your favorite files for quick access</p>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading favorites...</p>
          </div>
        ) : files.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-500">No favorite files yet</p>
            <p className="text-sm text-gray-400 mt-2">Click the star icon on any file to add it to favorites</p>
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

