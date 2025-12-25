import { useState } from 'react'
import { uploadFile } from '../api/files'
import { useAuth } from '../contexts/AuthContext'
import toast from 'react-hot-toast'

export default function FileUpload({ onUploadComplete }) {
  const { user } = useAuth()
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [compress, setCompress] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const [showPasskeyPrompt, setShowPasskeyPrompt] = useState(false)
  const [pendingFile, setPendingFile] = useState(null)
  const [passkey, setPasskey] = useState('')

  const handleUpload = async (file, providedPasskey = null) => {
    if (!file) return

    setUploading(true)
    setProgress(0)

    try {
      await uploadFile(file, compress, providedPasskey, (percentCompleted) => {
        setProgress(percentCompleted)
      })
      toast.success('File uploaded successfully')
      setPasskey('')
      setShowPasskeyPrompt(false)
      setPendingFile(null)
      onUploadComplete()
    } catch (error) {
      const errorDetail = error.response?.data?.detail || ''
      if (errorDetail.includes('passkey') && !providedPasskey) {
        // Passkey required - show prompt
        setPendingFile(file)
        setShowPasskeyPrompt(true)
        setUploading(false)
        setProgress(0)
      } else {
        toast.error(errorDetail || 'Upload failed')
        setUploading(false)
        setProgress(0)
      }
    }
  }
  
  const handlePasskeySubmit = () => {
    if (pendingFile) {
      handleUpload(pendingFile, passkey)
    }
  }

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    if (file) handleUpload(file)
  }

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleUpload(e.dataTransfer.files[0])
    }
  }

  return (
    <div className="bg-white rounded-lg shadow p-6 mb-8">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">Upload File</h2>
      
      <div
        className={`border-2 border-dashed rounded-lg p-8 text-center ${
          dragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        {uploading ? (
          <div>
            <div className="mb-4">
              <div className="w-full bg-gray-200 rounded-full h-2.5">
                <div
                  className="bg-blue-600 h-2.5 rounded-full transition-all duration-300"
                  style={{ width: `${progress}%` }}
                ></div>
              </div>
              <p className="mt-2 text-sm text-gray-600">Uploading... {progress}%</p>
            </div>
          </div>
        ) : (
          <>
            <svg
              className="mx-auto h-12 w-12 text-gray-400"
              stroke="currentColor"
              fill="none"
              viewBox="0 0 48 48"
              aria-hidden="true"
            >
              <path
                d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <div className="mt-4">
              <label htmlFor="file-upload" className="cursor-pointer">
                <span className="mt-2 block text-sm font-medium text-gray-900">
                  Drop files here or click to browse
                </span>
                <input
                  id="file-upload"
                  name="file-upload"
                  type="file"
                  className="sr-only"
                  onChange={handleFileChange}
                  disabled={uploading}
                />
              </label>
            </div>
          </>
        )}
      </div>

      <div className="mt-4 flex items-center">
        <input
          type="checkbox"
          id="compress"
          checked={compress}
          onChange={(e) => setCompress(e.target.checked)}
          disabled={uploading}
          className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
        />
        <label htmlFor="compress" className="ml-2 block text-sm text-gray-700">
          Enable gzip compression
        </label>
      </div>
      
      {/* Passkey Prompt Modal */}
      {showPasskeyPrompt && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50 flex items-center justify-center">
          <div className="relative bg-white p-6 rounded-lg shadow-xl w-full max-w-md">
            <h3 className="text-lg font-bold text-gray-900 mb-4">Write Passkey Required</h3>
            <p className="text-sm text-gray-600 mb-4">
              A write passkey is required to upload files. Please enter your passkey.
            </p>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Write Passkey
              </label>
              <input
                type="text"
                value={passkey}
                onChange={(e) => setPasskey(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    handlePasskeySubmit()
                  }
                }}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Enter your write passkey"
                autoFocus
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => {
                  setShowPasskeyPrompt(false)
                  setPasskey('')
                  setPendingFile(null)
                }}
                className="px-4 py-2 text-gray-700 bg-gray-200 rounded-md hover:bg-gray-300"
              >
                Cancel
              </button>
              <button
                onClick={handlePasskeySubmit}
                disabled={!passkey.trim()}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-400"
              >
                Upload
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
