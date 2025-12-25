import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import * as foldersApi from '../api/folders'
import * as locksApi from '../api/locks'
import toast from 'react-hot-toast'

export default function FolderList({ onFolderSelect, selectedFolderId }) {
  const { user } = useAuth()
  const [folders, setFolders] = useState([])
  const [folderLocks, setFolderLocks] = useState({})
  const [loading, setLoading] = useState(false)
  const [showPasswordPrompt, setShowPasswordPrompt] = useState(false)
  const [password, setPassword] = useState('')
  const [durationHours, setDurationHours] = useState(5) // Default 5 hours
  const [pendingAction, setPendingAction] = useState(null) // { type: 'lock' | 'unlock', folderId: string }
  

  useEffect(() => {
    loadFolders()
  }, [])

  const loadFolders = async () => {
    try {
      const data = await foldersApi.listFolders({})
      setFolders(data)
      // Load lock status for each folder
      for (const folder of data) {
        try {
          const lock = await locksApi.getFolderLockStatus(folder.id).catch(() => null)
          if (lock) {
            setFolderLocks(prev => ({ ...prev, [folder.id]: lock }))
          }
        } catch {}
      }
    } catch (error) {
      console.error('Failed to load folders:', error)
    }
  }

  const handleLock = (folderId, e) => {
    e.stopPropagation()
    setPendingAction({ type: 'lock', folderId })
    setDurationHours(5) // Reset to default
    setShowPasswordPrompt(true)
  }

  const handleUnlock = (folderId, e) => {
    e.stopPropagation()
    setPendingAction({ type: 'unlock', folderId })
    setShowPasswordPrompt(true)
  }

  const confirmLockAction = async () => {
    if (!password.trim() || !pendingAction) {
      toast.error('Please enter your password')
      return
    }

    setLoading(true)
    try {
      if (pendingAction.type === 'lock') {
        await locksApi.acquireFolderLock(pendingAction.folderId, password, durationHours)
        const lock = await locksApi.getFolderLockStatus(pendingAction.folderId)
        setFolderLocks(prev => ({ ...prev, [pendingAction.folderId]: lock }))
        toast.success(`Folder locked successfully for ${durationHours} hour${durationHours !== 1 ? 's' : ''}`)
      } else if (pendingAction.type === 'unlock') {
        await locksApi.releaseFolderLock(pendingAction.folderId, password)
        setFolderLocks(prev => {
          const next = { ...prev }
          delete next[pendingAction.folderId]
          return next
        })
        toast.success('Folder unlocked successfully')
      }
      setShowPasswordPrompt(false)
      setPassword('')
      setDurationHours(5) // Reset to default
      setPendingAction(null)
    } catch (error) {
      const errorDetail = error.response?.data?.detail || ''
      toast.error(errorDetail || 'Failed to lock/unlock folder')
    } finally {
      setLoading(false)
    }
  }

  const isLocked = (folderId) => !!folderLocks[folderId]
  const isLockedByCurrentUser = (folderId) => {
    const lock = folderLocks[folderId]
    return lock && lock.user_id === user?.sub
  }

  if (folders.length === 0) {
    return null
  }

  return (
    <div className="mb-6 bg-white rounded-lg shadow p-4">
      <h3 className="text-lg font-medium text-gray-900 mb-3">Folders</h3>
      <div className="flex flex-wrap gap-2">
        {folders.map((folder) => {
          const locked = isLocked(folder.id)
          const lockedByMe = isLockedByCurrentUser(folder.id)
          
          return (
            <div
              key={folder.id}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg border cursor-pointer transition ${
                selectedFolderId === folder.id
                  ? 'bg-blue-50 border-blue-500'
                  : 'bg-gray-50 border-gray-300 hover:bg-gray-100'
              }`}
              onClick={() => onFolderSelect?.(folder.id)}
            >
              <svg className="w-5 h-5 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
              </svg>
              <span className="text-sm font-medium text-gray-900">{folder.name}</span>
              {locked && (
                <span className={`text-xs px-2 py-0.5 rounded ${
                  lockedByMe ? 'bg-yellow-100 text-yellow-800' : 'bg-red-100 text-red-800'
                }`}>
                  🔒 {lockedByMe ? 'Locked by you' : 'Locked'}
                </span>
              )}
              {!locked && (folder.owner_id === user?.sub || user?.is_admin) && (
                <button
                  onClick={(e) => handleLock(folder.id, e)}
                  disabled={loading}
                  className="text-xs text-blue-600 hover:text-blue-800 disabled:text-gray-400"
                  title="Lock folder"
                >
                  🔓 Lock
                </button>
              )}
              {locked && lockedByMe && (
                <button
                  onClick={(e) => handleUnlock(folder.id, e)}
                  disabled={loading}
                  className="text-xs text-green-600 hover:text-green-800 disabled:text-gray-400"
                  title="Unlock folder"
                >
                  🔓 Unlock
                </button>
              )}
            </div>
          )
        })}
      </div>

      {/* Password Prompt Modal */}
      {showPasswordPrompt && pendingAction && (
        <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50 flex items-center justify-center">
          <div className="relative bg-white p-6 rounded-lg shadow-xl w-full max-w-md">
            <h3 className="text-lg font-bold text-gray-900 mb-4">
              {pendingAction.type === 'lock' ? 'Lock Folder' : 'Unlock Folder'}
            </h3>
            <p className="text-sm text-gray-600 mb-4">
              {pendingAction.type === 'lock' 
                ? 'Please enter a password for this folder and select lock duration. This password will be required to unlock or access this folder.' 
                : 'Please enter the folder lock password to unlock this folder.'}
            </p>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                {pendingAction.type === 'lock' ? 'Folder Lock Password' : 'Folder Lock Password'}
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    confirmLockAction()
                  }
                }}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder={pendingAction.type === 'lock' ? 'Enter password for this folder' : 'Enter folder lock password'}
                autoFocus
              />
              {pendingAction.type === 'lock' && (
                <p className="text-xs text-gray-500 mt-1">
                  This password is specific to this folder. Remember it to unlock or access this folder later.
                </p>
              )}
            </div>
            {pendingAction.type === 'lock' && (
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Lock Duration (hours)
                </label>
                <select
                  value={durationHours}
                  onChange={(e) => setDurationHours(Number(e.target.value))}
                  className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value={1}>1 hour</option>
                  <option value={2}>2 hours</option>
                  <option value={5}>5 hours</option>
                  <option value={12}>12 hours</option>
                  <option value={24}>24 hours (1 day)</option>
                  <option value={48}>48 hours (2 days)</option>
                  <option value={72}>72 hours (3 days)</option>
                  <option value={168}>168 hours (1 week)</option>
                  <option value={336}>336 hours (2 weeks)</option>
                  <option value={720}>720 hours (30 days)</option>
                </select>
                <p className="text-xs text-gray-500 mt-1">
                  The folder will remain locked for {durationHours} hour{durationHours !== 1 ? 's' : ''} ({durationHours < 24 ? `${durationHours} hour${durationHours !== 1 ? 's' : ''}` : `${Math.round(durationHours / 24)} day${Math.round(durationHours / 24) !== 1 ? 's' : ''}`})
                </p>
              </div>
            )}
            <div className="flex justify-end gap-2">
              <button
                onClick={() => {
                  setShowPasswordPrompt(false)
                  setPassword('')
                  setDurationHours(5) // Reset to default
                  setPendingAction(null)
                }}
                className="px-4 py-2 text-gray-700 bg-gray-200 rounded-md hover:bg-gray-300"
              >
                Cancel
              </button>
              <button
                onClick={confirmLockAction}
                disabled={loading || !password.trim()}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-400"
              >
                {loading ? 'Processing...' : 'Confirm'}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  )
}

