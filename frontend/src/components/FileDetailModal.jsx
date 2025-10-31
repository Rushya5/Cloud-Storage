import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import toast from 'react-hot-toast'
import * as filesApi from '../api/files'
import * as locksApi from '../api/locks'

export default function FileDetailModal({ file, onClose, onAction }) {
  const { user } = useAuth()
  const [versions, setVersions] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadVersions()
  }, [file.id])

  const loadVersions = async () => {
    try {
      const data = await filesApi.getFileVersions(file.id)
      setVersions(data)
    } catch (error) {
      console.error('Failed to load versions:', error)
    }
  }

  const handleLock = async () => {
    setLoading(true)
    try {
      await locksApi.acquireLock(file.id)
      toast.success('File locked successfully')
      onAction()
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to lock file')
    } finally {
      setLoading(false)
    }
  }

  const handleUnlock = async () => {
    setLoading(true)
    try {
      await locksApi.releaseLock(file.id)
      toast.success('File unlocked successfully')
      onAction()
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to unlock file')
    } finally {
      setLoading(false)
    }
  }

  const handleForceUnlock = async () => {
    if (!confirm('Are you sure you want to force unlock this file?')) return
    
    setLoading(true)
    try {
      await locksApi.forceReleaseLock(file.id)
      toast.success('File force-unlocked successfully')
      onAction()
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to force unlock file')
    } finally {
      setLoading(false)
    }
  }

  const handleDownload = async () => {
    try {
      const blob = await filesApi.downloadFile(file.id)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = file.original_filename
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
      toast.success('Download started')
    } catch (error) {
      toast.error('Download failed')
    }
  }

  const handleDelete = async () => {
    if (!confirm('Are you sure you want to delete this file? This action cannot be undone.')) return
    
    setLoading(true)
    try {
      await filesApi.deleteFile(file.id)
      toast.success('File deleted successfully')
      onAction()
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to delete file')
    } finally {
      setLoading(false)
    }
  }

  const handleRestoreVersion = async (versionNumber) => {
    if (!confirm(`Restore to version ${versionNumber}?`)) return
    
    setLoading(true)
    try {
      await filesApi.restoreVersion(file.id, versionNumber)
      toast.success(`Restored to version ${versionNumber}`)
      onAction()
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to restore version')
    } finally {
      setLoading(false)
    }
  }

  const isOwner = user?.sub === file.owner_id
  const isAdmin = user?.is_admin
  const isLocked = !!file.lock_info
  const isLockedByCurrentUser = file.lock_info?.user_id === user?.sub

  return (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" onClick={onClose}>
      <div className="relative top-20 mx-auto p-5 border w-full max-w-2xl shadow-lg rounded-md bg-white" onClick={(e) => e.stopPropagation()}>
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-2xl font-bold text-gray-900">File Details</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="space-y-4">
          <div>
            <h4 className="text-sm font-medium text-gray-500">File Name</h4>
            <p className="mt-1 text-sm text-gray-900">{file.original_filename}</p>
          </div>

          <div>
            <h4 className="text-sm font-medium text-gray-500">Owner</h4>
            <p className="mt-1 text-sm text-gray-900">{file.owner_email}</p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <h4 className="text-sm font-medium text-gray-500">Size</h4>
              <p className="mt-1 text-sm text-gray-900">{(file.size / 1024).toFixed(2)} KB</p>
            </div>
            <div>
              <h4 className="text-sm font-medium text-gray-500">Version</h4>
              <p className="mt-1 text-sm text-gray-900">v{file.version}</p>
            </div>
          </div>

          <div>
            <h4 className="text-sm font-medium text-gray-500">Lock Status</h4>
            {isLocked ? (
              <div className="mt-1">
                <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-yellow-100 text-yellow-800">
                  Locked by {file.lock_info.user_email}
                </span>
              </div>
            ) : (
              <span className="mt-1 inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-green-100 text-green-800">
                Available
              </span>
            )}
          </div>

          {versions.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-500 mb-2">Version History</h4>
              <div className="max-h-40 overflow-y-auto border rounded">
                {versions.map((version) => (
                  <div key={version.id} className="p-2 border-b last:border-b-0 flex justify-between items-center">
                    <div>
                      <span className="text-sm font-medium">Version {version.version_number}</span>
                      <span className="text-xs text-gray-500 ml-2">
                        {new Date(version.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    {(isOwner || isAdmin) && isLockedByCurrentUser && (
                      <button
                        onClick={() => handleRestoreVersion(version.version_number)}
                        disabled={loading}
                        className="text-xs text-blue-600 hover:text-blue-800"
                      >
                        Restore
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="flex flex-wrap gap-2 pt-4">
            <button
              onClick={handleDownload}
              className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700"
            >
              Download
            </button>

            {!isLocked && (isOwner || isAdmin) && (
              <button
                onClick={handleLock}
                disabled={loading}
                className="flex-1 bg-yellow-600 text-white px-4 py-2 rounded-md hover:bg-yellow-700 disabled:bg-gray-400"
              >
                Lock File
              </button>
            )}

            {isLocked && isLockedByCurrentUser && (
              <button
                onClick={handleUnlock}
                disabled={loading}
                className="flex-1 bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 disabled:bg-gray-400"
              >
                Unlock File
              </button>
            )}

            {isLocked && isAdmin && !isLockedByCurrentUser && (
              <button
                onClick={handleForceUnlock}
                disabled={loading}
                className="flex-1 bg-orange-600 text-white px-4 py-2 rounded-md hover:bg-orange-700 disabled:bg-gray-400"
              >
                Force Unlock
              </button>
            )}

            {(isOwner || isAdmin) && (
              <button
                onClick={handleDelete}
                disabled={loading}
                className="flex-1 bg-red-600 text-white px-4 py-2 rounded-md hover:bg-red-700 disabled:bg-gray-400"
              >
                Delete File
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
