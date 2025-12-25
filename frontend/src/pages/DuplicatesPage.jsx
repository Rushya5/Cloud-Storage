import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import * as duplicatesApi from '../api/duplicates'
import toast from 'react-hot-toast'

export default function DuplicatesPage() {
  const { user } = useAuth()
  const [loading, setLoading] = useState(true)
  const [duplicates, setDuplicates] = useState({})
  const [stats, setStats] = useState(null)
  const [selectedChecksum, setSelectedChecksum] = useState(null)
  const [keepFileId, setKeepFileId] = useState(null)

  useEffect(() => {
    loadDuplicates()
  }, [])

  const loadDuplicates = async () => {
    try {
      setLoading(true)
      const [duplicatesData, statsData] = await Promise.all([
        duplicatesApi.findDuplicates(true),
        duplicatesApi.getDuplicateStats(true)
      ])
      setDuplicates(duplicatesData)
      setStats(statsData)
    } catch (error) {
      toast.error('Failed to load duplicates')
      console.error('Error loading duplicates:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleDeduplicate = async (checksum, fileToKeep) => {
    if (!confirm(`Are you sure you want to delete ${duplicates[checksum].length - 1} duplicate file(s)? This action cannot be undone.`)) {
      return
    }

    try {
      const result = await duplicatesApi.deduplicateFiles(checksum, fileToKeep.id)
      toast.success(`Successfully deduplicated! Freed ${result.freed_space_mb} MB`)
      // Reload duplicates
      await loadDuplicates()
      setSelectedChecksum(null)
      setKeepFileId(null)
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to deduplicate files')
      console.error('Error deduplicating:', error)
    }
  }

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString()
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-7xl mx-auto">
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading duplicates...</p>
          </div>
        </div>
      </div>
    )
  }

  const duplicateGroups = Object.entries(duplicates)
  const hasDuplicates = duplicateGroups.length > 0

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Duplicate Files</h1>
          <p className="text-gray-600">Find and remove duplicate files to save storage space</p>
        </div>

        {stats && (
          <div className="bg-white rounded-lg shadow p-6 mb-8">
            <h2 className="text-xl font-semibold mb-4">Statistics</h2>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-blue-50 rounded-lg p-4">
                <div className="text-sm text-gray-600">Duplicate Groups</div>
                <div className="text-2xl font-bold text-blue-600">{stats.total_duplicate_groups}</div>
              </div>
              <div className="bg-yellow-50 rounded-lg p-4">
                <div className="text-sm text-gray-600">Duplicate Files</div>
                <div className="text-2xl font-bold text-yellow-600">{stats.total_duplicate_files}</div>
              </div>
              <div className="bg-red-50 rounded-lg p-4">
                <div className="text-sm text-gray-600">Wasted Space</div>
                <div className="text-2xl font-bold text-red-600">{stats.total_wasted_space_mb} MB</div>
              </div>
              <div className="bg-green-50 rounded-lg p-4">
                <div className="text-sm text-gray-600">Potential Savings</div>
                <div className="text-2xl font-bold text-green-600">{stats.total_wasted_space_gb} GB</div>
              </div>
            </div>
          </div>
        )}

        {!hasDuplicates ? (
          <div className="bg-white rounded-lg shadow p-12 text-center">
            <div className="text-6xl mb-4">✅</div>
            <h2 className="text-2xl font-semibold text-gray-900 mb-2">No Duplicates Found</h2>
            <p className="text-gray-600">Great! You don't have any duplicate files.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {duplicateGroups.map(([checksum, files]) => (
              <div key={checksum} className="bg-white rounded-lg shadow">
                <div className="p-6 border-b">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        {files.length} Duplicate File{files.length > 1 ? 's' : ''}
                      </h3>
                      <p className="text-sm text-gray-500">
                        Size: {formatFileSize(files[0].size)} each • 
                        Wasted: {formatFileSize((files.length - 1) * files[0].size)}
                      </p>
                      <p className="text-xs text-gray-400 mt-1 font-mono">
                        Checksum: {checksum.substring(0, 16)}...
                      </p>
                    </div>
                    <button
                      onClick={() => {
                        if (selectedChecksum === checksum) {
                          setSelectedChecksum(null)
                          setKeepFileId(null)
                        } else {
                          setSelectedChecksum(checksum)
                          setKeepFileId(files[0].id) // Default to first file
                        }
                      }}
                      className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
                    >
                      {selectedChecksum === checksum ? 'Cancel' : 'Deduplicate'}
                    </button>
                  </div>
                </div>

                {selectedChecksum === checksum && (
                  <div className="p-6 bg-yellow-50 border-b">
                    <p className="text-sm text-yellow-800 mb-4">
                      Select which file to keep. All other duplicate files will be deleted.
                    </p>
                    <div className="space-y-2">
                      {files.map((file) => (
                        <label
                          key={file.id}
                          className={`flex items-center p-3 rounded border-2 cursor-pointer ${
                            keepFileId === file.id
                              ? 'border-blue-500 bg-blue-50'
                              : 'border-gray-200 bg-white hover:border-gray-300'
                          }`}
                        >
                          <input
                            type="radio"
                            name={`keep-${checksum}`}
                            value={file.id}
                            checked={keepFileId === file.id}
                            onChange={(e) => setKeepFileId(e.target.value)}
                            className="mr-3"
                          />
                          <div className="flex-1">
                            <div className="font-medium text-gray-900">{file.original_filename}</div>
                            <div className="text-sm text-gray-500">
                              Uploaded: {formatDate(file.created_at)} • 
                              Size: {formatFileSize(file.size)}
                            </div>
                          </div>
                          {keepFileId === file.id && (
                            <span className="ml-3 px-2 py-1 bg-blue-600 text-white text-xs rounded">
                              Keep This
                            </span>
                          )}
                        </label>
                      ))}
                    </div>
                    <div className="mt-4 flex justify-end gap-3">
                      <button
                        onClick={() => {
                          setSelectedChecksum(null)
                          setKeepFileId(null)
                        }}
                        className="px-4 py-2 border border-gray-300 rounded text-gray-700 hover:bg-gray-50"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => {
                          const fileToKeep = files.find(f => f.id === keepFileId)
                          if (fileToKeep) {
                            handleDeduplicate(checksum, fileToKeep)
                          }
                        }}
                        className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
                      >
                        Delete {files.length - 1} Duplicate{files.length > 2 ? 's' : ''}
                      </button>
                    </div>
                  </div>
                )}

                <div className="p-6">
                  <div className="space-y-3">
                    {files.map((file, index) => (
                      <div
                        key={file.id}
                        className="flex items-center justify-between p-3 bg-gray-50 rounded"
                      >
                        <div className="flex-1">
                          <div className="font-medium text-gray-900">{file.original_filename}</div>
                          <div className="text-sm text-gray-500">
                            Uploaded: {formatDate(file.created_at)} • 
                            Size: {formatFileSize(file.size)}
                          </div>
                        </div>
                        <div className="text-sm text-gray-400">
                          #{index + 1}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

