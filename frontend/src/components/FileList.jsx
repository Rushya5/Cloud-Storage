import { useState } from 'react'
import { bulkDelete, bulkMove } from '../api/files'
import { listFolders } from '../api/folders'
import toast from 'react-hot-toast'

export default function FileList({ files, onFileClick }) {
  const [selected, setSelected] = useState({})
  const [folders, setFolders] = useState([])
  const [showBulk, setShowBulk] = useState(false)

  const toggleSelect = (fileId) => {
    setSelected((prev) => ({ ...prev, [fileId]: !prev[fileId] }))
  }
  const selectedIds = Object.entries(selected).filter(([, v]) => v).map(([k]) => k)
  const hasSelection = selectedIds.length > 0

  const ensureFoldersLoaded = async () => {
    if (folders.length === 0) {
      try {
        const data = await listFolders({})
        setFolders(data)
      } catch {}
    }
  }

  const onBulkDelete = async () => {
    if (!hasSelection) return
    try {
      const res = await bulkDelete(selectedIds)
      toast.success(res.message || 'Deleted')
      setSelected({})
      window.location.reload()
    } catch {
      toast.error('Failed to delete')
    }
  }

  const onBulkMove = async (folderId) => {
    if (!hasSelection) return
    try {
      const res = await bulkMove(selectedIds, folderId || null)
      toast.success(res.message || 'Moved')
      setSelected({})
      setShowBulk(false)
      window.location.reload()
    } catch {
      toast.error('Failed to move')
    }
  }
  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  if (files.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-12 text-center">
        <svg
          className="mx-auto h-12 w-12 text-gray-400"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
          />
        </svg>
        <h3 className="mt-2 text-sm font-medium text-gray-900">No files</h3>
        <p className="mt-1 text-sm text-gray-500">Get started by uploading a file</p>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3">
        <div className="text-sm text-gray-600">{hasSelection ? `${selectedIds.length} selected` : `${files.length} files`}</div>
        <div className="flex items-center gap-2">
          <button
            className={`px-3 py-1.5 rounded ${hasSelection ? 'bg-red-600 text-white' : 'bg-gray-200 text-gray-500 cursor-not-allowed'}`}
            disabled={!hasSelection}
            onClick={onBulkDelete}
          >
            Delete Selected
          </button>
          <div className="relative">
            <button
              className={`px-3 py-1.5 rounded ${hasSelection ? 'bg-blue-600 text-white' : 'bg-gray-200 text-gray-500 cursor-not-allowed'}`}
              disabled={!hasSelection}
              onClick={async () => { await ensureFoldersLoaded(); setShowBulk((v) => !v) }}
            >
              Move To...
            </button>
            {showBulk && (
              <div className="absolute right-0 mt-2 w-56 bg-white border rounded shadow z-10">
                <button className="w-full text-left px-3 py-2 hover:bg-gray-50" onClick={() => onBulkMove(null)}>Root</button>
                <div className="max-h-64 overflow-auto">
                  {folders.map((f) => (
                    <button key={f.id} className="w-full text-left px-3 py-2 hover:bg-gray-50" onClick={() => onBulkMove(f.id)}>
                      {f.name}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3">
              <input
                type="checkbox"
                onChange={(e) => {
                  const checked = e.target.checked
                  const next = {}
                  files.forEach((f) => { next[f.id] = checked })
                  setSelected(next)
                }}
              />
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              File Name
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Owner
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Size
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Version
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Status
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Uploaded
            </th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {files.map((file) => (
            <tr
              key={file.id}
              onClick={() => onFileClick(file)}
              className="hover:bg-gray-50 cursor-pointer transition duration-150"
            >
              <td className="px-6 py-4">
                <input
                  type="checkbox"
                  checked={!!selected[file.id]}
                  onChange={(e) => { e.stopPropagation(); toggleSelect(file.id) }}
                  onClick={(e) => e.stopPropagation()}
                />
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <div className="flex items-center">
                  <div className="flex-shrink-0 h-10 w-10">
                    <div className="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
                      <svg className="h-6 w-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                      </svg>
                    </div>
                  </div>
                  <div className="ml-4">
                    <div className="text-sm font-medium text-gray-900">
                      {file.original_filename}
                    </div>
                    <div className="text-sm text-gray-500">
                      {file.is_compressed && (
                        <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800">
                          Compressed
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <div className="text-sm text-gray-900">{file.owner_email}</div>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {formatFileSize(file.size)}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                v{file.version}
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                {file.lock_info ? (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                    Locked by {file.lock_info.user_email}
                  </span>
                ) : (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                    Available
                  </span>
                )}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {formatDate(file.created_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
