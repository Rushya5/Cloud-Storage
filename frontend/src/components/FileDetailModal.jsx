import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import toast from 'react-hot-toast'
import * as filesApi from '../api/files'
import * as locksApi from '../api/locks'
import * as sharingApi from '../api/sharing'
import * as tagsApi from '../api/tags'
import * as commentsApi from '../api/comments'
import * as favoritesApi from '../api/favorites'
import * as usersApi from '../api/users'
import apiClient from '../api/client'

export default function FileDetailModal({ file, onClose, onAction }) {
  const { user } = useAuth()
  const [versions, setVersions] = useState([])
  const [loading, setLoading] = useState(false)
  const [showPreview, setShowPreview] = useState(false)
  const [shareEmail, setShareEmail] = useState('')
  const [selectedUserEmails, setSelectedUserEmails] = useState([]) // Array of selected user emails
  const [sharePublic, setSharePublic] = useState(false)
  const [sharePermission, setSharePermission] = useState('read')
  const [shareLink, setShareLink] = useState('')
  const [activeTab, setActiveTab] = useState('details')
  const [users, setUsers] = useState([])
  const [showUserSelector, setShowUserSelector] = useState(false)
  
  // Tags state
  const [tags, setTags] = useState([])
  const [availableTags, setAvailableTags] = useState([])
  const [showTagSelector, setShowTagSelector] = useState(false)
  const [newTagName, setNewTagName] = useState('')
  const [newTagColor, setNewTagColor] = useState('#3B82F6')
  
  // Comments state
  const [comments, setComments] = useState([])
  const [newComment, setNewComment] = useState('')
  const [replyingTo, setReplyingTo] = useState(null)
  
  // Favorites state
  const [isFavorite, setIsFavorite] = useState(false)
  
  // Password prompt state
  const [showPasswordPrompt, setShowPasswordPrompt] = useState(false)
  const [password, setPassword] = useState('')
  const [durationHours, setDurationHours] = useState(5) // Default 5 hours
  const [pendingAction, setPendingAction] = useState(null) // 'lock', 'unlock', 'download', 'download-shared', 'preview', 'delete'
  
  
  // Preview state
  const [previewInfo, setPreviewInfo] = useState(null)
  const [selectedViewer, setSelectedViewer] = useState('google') // 'google', 'office', or 'download'

  useEffect(() => {
    // Only load data if file exists and has an id
    if (file && file.id) {
      // Use setTimeout to ensure modal is fully rendered before loading data
      const timer = setTimeout(() => {
        try {
          loadVersions()
          loadTags()
          loadComments()
          checkFavorite()
        } catch (error) {
          console.error('Error loading file data:', error)
        }
      }, 100)
      
      return () => clearTimeout(timer)
    }
  }, [file?.id])

  const loadVersions = async () => {
    if (!file?.id) return
    try {
      const data = await filesApi.getFileVersions(file.id)
      setVersions(data || [])
    } catch (error) {
      const status = error.response?.status
      // Handle 404 - file not found
      if (status === 404) {
        console.error('File not found (404) when loading versions:', file.id)
        toast.error('File not found. It may have been deleted.')
        if (onClose) {
          setTimeout(() => onClose(), 2000)
        }
        return
      }
      // Silently fail for shared files that may not have version access
      // Don't log 403 errors as they're expected for shared files without version access
      if (status !== 403) {
        console.error('Failed to load versions:', error)
      }
      setVersions([])
    }
  }

  const loadTags = async () => {
    if (!file?.id) return
    try {
      const [fileTags, allTags] = await Promise.all([
        tagsApi.getFileTags(file.id).catch((err) => {
          // Re-throw 404 to handle it
          if (err.response?.status === 404) {
            throw err
          }
          return { tags: [] }
        }),
        tagsApi.listTags().catch(() => [])
      ])
      setTags(fileTags?.tags || [])
      setAvailableTags(allTags || [])
    } catch (error) {
      const status = error.response?.status
      // Handle 404 - file not found
      if (status === 404) {
        console.error('File not found (404) when loading tags:', file.id)
        return
      }
      // Don't log 403 errors as they're expected for shared files without tag access
      if (status !== 403) {
        console.error('Failed to load tags:', error)
      }
      setTags([])
      setAvailableTags([])
    }
  }

  const loadComments = async () => {
    if (!file?.id) return
    try {
      const data = await commentsApi.getFileComments(file.id)
      setComments(data || [])
    } catch (error) {
      const status = error.response?.status
      // Handle 404 - file not found
      if (status === 404) {
        console.error('File not found (404) when loading comments:', file.id)
        return
      }
      // Silently fail for shared files that may not have comment access
      // Don't log 403 errors as they're expected for shared files without comment access
      if (status !== 403) {
        console.error('Failed to load comments:', error)
      }
      setComments([])
    }
  }

  const checkFavorite = async () => {
    if (!file?.id) return
    try {
      const favorites = await favoritesApi.getFavorites()
      setIsFavorite(favorites?.some(f => f.id === file.id) || false)
    } catch (error) {
      // Silently fail - favorites check is not critical
      // Don't log 401/403 errors as they might be expected
      if (error.response?.status !== 401 && error.response?.status !== 403) {
        console.error('Failed to check favorite:', error)
      }
      setIsFavorite(false)
    }
  }

  const handleLock = () => {
    setPendingAction('lock')
    setDurationHours(5) // Reset to default
    setShowPasswordPrompt(true)
  }

  const handleUnlock = () => {
    setPendingAction('unlock')
    setShowPasswordPrompt(true)
    setPassword('') // Clear password field
  }

  const confirmLockAction = async () => {
    if (!password.trim()) {
      toast.error(pendingAction === 'delete' ? 'Please enter your write passkey' : 'Please enter your lock password')
      return
    }

    setLoading(true)
    try {
      if (pendingAction === 'lock') {
        await locksApi.acquireLock(file.id, password, durationHours)
        toast.success(`File locked successfully for ${durationHours} hour${durationHours !== 1 ? 's' : ''}`)
        setShowPasswordPrompt(false)
        setPassword('')
        setDurationHours(5) // Reset to default
        setPendingAction(null)
        onAction()
      } else if (pendingAction === 'unlock') {
        await locksApi.releaseLock(file.id, password)
        toast.success('File unlocked successfully')
        setShowPasswordPrompt(false)
        setPassword('')
        setPendingAction(null)
        onAction()
        onClose() // Close modal to show updated state
      } else if (pendingAction === 'download') {
        // Verify access and download (for locked files)
        await filesApi.verifyFileAccess(file.id, password)
        setShowPasswordPrompt(false)
        const savedPassword = password
        setPassword('')
        setPendingAction(null)
        // Download with password
        await handleDownload(savedPassword)
      } else if (pendingAction === 'download-shared') {
        // Download shared file with write permission (requires admin passkey)
        setShowPasswordPrompt(false)
        const savedPasskey = password
        setPassword('')
        setPendingAction(null)
        // Download with passkey
        await handleDownload(null, savedPasskey)
      } else if (pendingAction === 'preview') {
        // Verify access and reload preview
        await filesApi.verifyFileAccess(file.id, password)
        setShowPasswordPrompt(false)
        const savedPassword = password
        setPassword('')
        setPendingAction(null)
        // Reload preview with password
        try {
          const previewInfo = await filesApi.previewFile(file.id, savedPassword)
          setPreviewInfo(previewInfo)
          setShowPreview(true)
        } catch (error) {
          toast.error('Failed to load preview')
        }
      } else if (pendingAction === 'delete') {
        // Delete with passkey
        await handleDelete(password)
      }
    } catch (error) {
      const errorDetail = error.response?.data?.detail || ''
      toast.error(errorDetail || (pendingAction === 'delete' ? 'Failed to verify passkey' : 'Failed to verify file lock password'))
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

  const handleDownload = async (providedPassword = null, providedPasskey = null) => {
    setLoading(true)
    try {
      const fileIsLocked = isLocked || !!file.lock_info
      const passwordToUse = providedPassword || (fileIsLocked ? null : undefined)
      
      // For shared files with write permission, passkey is required
      const passkeyToUse = providedPasskey || (isShared && fileSharePermission === 'write' ? null : undefined)
      
      const blob = await filesApi.downloadFile(file.id, passwordToUse, passkeyToUse)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = file?.original_filename || 'download'
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
      toast.success('Download started')
      setShowPasswordPrompt(false)
      setPassword('')
      setPendingAction(null)
    } catch (error) {
      // Check if error is due to locked file or passkey required
      const errorDetail = error.response?.data?.detail || error.response?.data?.message || ''
      const errorStatus = error.response?.status
      const isLockedError = errorStatus === 403 && (
        errorDetail.toLowerCase().includes('locked') ||
        errorDetail.toLowerCase().includes('password required') ||
        errorDetail.toLowerCase().includes('password')
      )
      const isPasskeyError = errorStatus === 403 && errorDetail.toLowerCase().includes('passkey')
      
      if (isPasskeyError && !providedPasskey) {
        // Passkey required for shared file with write permission
        setPendingAction('download-shared')
        setShowPasswordPrompt(true)
      } else if (isLockedError || (errorStatus === 403 && fileIsLocked)) {
        // File is locked, prompt for password
        setPendingAction('download')
        setShowPasswordPrompt(true)
      } else {
        toast.error(error.response?.data?.detail || error.response?.data?.message || 'Download failed')
      }
    } finally {
      setLoading(false)
    }
  }

  const handlePreview = async () => {
    // Check if file is locked
    const fileIsLocked = isLocked || !!file?.lock_info
    if (fileIsLocked) {
      // File is locked, prompt for password
      setPendingAction('preview')
      setShowPasswordPrompt(true)
      return
    }

    // File is not locked, load preview directly
    try {
      setPreviewInfo(null) // Reset to show loading
      setShowPreview(true) // Show preview container immediately
      const previewInfo = await filesApi.previewFile(file.id)
      console.log('Preview info received:', previewInfo)
      setPreviewInfo(previewInfo)
      
      // If it's an Office doc with a local IP, default to download view
      if (previewInfo && typeof previewInfo === 'object' && previewInfo.type === 'office' && previewInfo.preview_url) {
        const previewUrl = previewInfo.preview_url || ''
        const isLocalIP = previewUrl && (
          previewUrl.includes('localhost') ||
          previewUrl.includes('127.0.0.1') ||
          /172\.(1[6-9]|2[0-9]|3[01])\./.test(previewUrl) ||
          /192\.168\./.test(previewUrl) ||
          /10\./.test(previewUrl)
        )
        if (isLocalIP) {
          setSelectedViewer('download')
        }
      }
    } catch (error) {
      const errorDetail = error.response?.data?.detail || error.response?.data?.message || ''
      const errorStatus = error.response?.status
      
      // Handle 404 - file not found
      if (errorStatus === 404) {
        console.error('File not found (404) when loading preview:', file.id)
        toast.error('File not found. It may have been deleted.')
        setShowPreview(false)
        // Close modal if file doesn't exist
        if (onClose) {
          setTimeout(() => onClose(), 2000)
        }
        return
      }
      
      // Check if error is due to locked file
      const isLockedError = errorStatus === 403 && (
        errorDetail.toLowerCase().includes('locked') ||
        errorDetail.toLowerCase().includes('password required') ||
        errorDetail.toLowerCase().includes('password')
      )
      
      if (isLockedError) {
        // File is locked, prompt for password
        setShowPreview(false)
        setPendingAction('preview')
        setShowPasswordPrompt(true)
      } else {
        console.error('Failed to load preview:', error)
        console.error('Error details:', error.response?.data)
        toast.error(errorDetail || 'Failed to load preview')
        // Set a fallback preview URL
        setPreviewInfo(`${apiClient.defaults.baseURL}/files/${file.id}/preview`)
        setShowPreview(true)
      }
    }
  }

  const handleDelete = async (providedPasskey = null) => {
    if (!confirm('Are you sure you want to delete this file? This action cannot be undone.')) return
    
    setLoading(true)
    try {
      await filesApi.deleteFile(file.id, providedPasskey)
      toast.success('File deleted successfully')
      setShowPasswordPrompt(false)
      setPassword('')
      setPendingAction(null)
      onAction()
      onClose()
    } catch (error) {
      const errorDetail = error.response?.data?.detail || ''
      // Check if passkey is required
      if (errorDetail.toLowerCase().includes('passkey') && !providedPasskey) {
        // Passkey required - show prompt
        setPendingAction('delete')
        setShowPasswordPrompt(true)
        setPassword('') // Clear password field
      } else if (errorDetail.toLowerCase().includes('passkey') && providedPasskey) {
        // Passkey was provided but incorrect
        toast.error('Invalid passkey. Please try again.')
        setPendingAction('delete')
        setShowPasswordPrompt(true)
        setPassword('') // Clear password field
      } else {
        // Other error (permission denied, etc.)
        toast.error(errorDetail || 'Failed to delete file')
      }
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

  const handleCreateTag = async () => {
    if (!newTagName.trim()) return
    try {
      const tag = await tagsApi.createTag(newTagName, newTagColor)
      setAvailableTags([...availableTags, tag])
      setNewTagName('')
      toast.success('Tag created')
    } catch (error) {
      toast.error('Failed to create tag')
    }
  }

  const handleAddTag = async (tagId) => {
    try {
      await tagsApi.addTagToFile(file.id, tagId)
      await loadTags()
      toast.success('Tag added')
    } catch (error) {
      toast.error('Failed to add tag')
    }
  }

  const handleRemoveTag = async (tagId) => {
    try {
      await tagsApi.removeTagFromFile(file.id, tagId)
      await loadTags()
      toast.success('Tag removed')
    } catch (error) {
      toast.error('Failed to remove tag')
    }
  }

  const handleAddComment = async () => {
    if (!newComment.trim()) return
    try {
      await commentsApi.createComment(file.id, newComment, replyingTo)
      setNewComment('')
      setReplyingTo(null)
      await loadComments()
      toast.success('Comment added')
    } catch (error) {
      toast.error('Failed to add comment')
    }
  }

  const handleDeleteComment = async (commentId) => {
    try {
      await commentsApi.deleteComment(commentId)
      await loadComments()
      toast.success('Comment deleted')
    } catch (error) {
      toast.error('Failed to delete comment')
    }
  }

  const handleToggleFavorite = async () => {
    try {
      if (isFavorite) {
        await favoritesApi.removeFavorite(file.id)
        setIsFavorite(false)
        toast.success('Removed from favorites')
      } else {
        await favoritesApi.addFavorite(file.id)
        setIsFavorite(true)
        toast.success('Added to favorites')
      }
    } catch (error) {
      toast.error('Failed to update favorite')
    }
  }

  // Don't render if file is not available
  if (!file || !file.id) {
    return null
  }

  // Safely access file properties with defaults
  const isOwner = user?.sub === file?.owner_id
  const isAdmin = user?.is_admin
  const isLocked = !!file?.lock_info
  const isLockedByCurrentUser = file?.lock_info?.user_id === user?.sub
  const fileSharePermission = file?.share_permission // 'read' or 'write' if file is shared
  const isShared = !!fileSharePermission
  
  // Load users when component mounts if admin
  useEffect(() => {
    const loadUsers = async () => {
      if (isAdmin) {
        try {
          const data = await usersApi.listUsers()
          setUsers(data)
        } catch (error) {
          console.error('Failed to load users:', error)
        }
      }
    }
    loadUsers()
  }, [isAdmin])

  const renderComments = (commentList, depth = 0) => {
    return commentList.map(comment => (
      <div key={comment.id} className={`border-l-2 pl-4 ${depth > 0 ? 'ml-4' : ''}`}>
        <div className="flex justify-between items-start mb-2">
          <div>
            <span className="font-medium text-sm">{comment.user_email}</span>
            <span className="text-xs text-gray-500 ml-2">
              {new Date(comment.created_at).toLocaleString()}
            </span>
          </div>
          {(comment.user_id === user?.sub || isAdmin) && (
            <button
              onClick={() => handleDeleteComment(comment.id)}
              className="text-xs text-red-600 hover:text-red-800"
            >
              Delete
            </button>
          )}
        </div>
        <p className="text-sm text-gray-700 mb-2">{comment.content}</p>
        {depth === 0 && (
          <button
            onClick={() => setReplyingTo(comment.id)}
            className="text-xs text-blue-600 hover:text-blue-800"
          >
            Reply
          </button>
        )}
        {comment.replies && comment.replies.length > 0 && (
          <div className="mt-2">
            {renderComments(comment.replies, depth + 1)}
          </div>
        )}
      </div>
    ))
  }

  return (
    <div 
      className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" 
      onClick={(e) => {
        // Only close if password prompt is not open and click is on backdrop (not modal content)
        if (!showPasswordPrompt && e.target === e.currentTarget) {
          onClose()
        }
      }}
    >
        <div className="relative top-10 mx-auto p-5 border w-full max-w-4xl shadow-lg rounded-md bg-white max-h-[90vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
          <div className="flex justify-between items-center mb-4 sticky top-0 bg-white pb-2 border-b">
            <h3 className="text-2xl font-bold text-gray-900">{file?.original_filename || 'Unknown File'}</h3>
          <div className="flex items-center gap-2">
            <button
              onClick={handleToggleFavorite}
              className={`p-2 rounded ${isFavorite ? 'text-yellow-500' : 'text-gray-400'} hover:bg-gray-100`}
              title={isFavorite ? 'Remove from favorites' : 'Add to favorites'}
            >
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
              </svg>
            </button>
            <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
              <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex border-b mb-4">
          <button
            onClick={() => setActiveTab('details')}
            className={`px-4 py-2 ${activeTab === 'details' ? 'border-b-2 border-blue-500 text-blue-600' : 'text-gray-600'}`}
          >
            Details
          </button>
          <button
            onClick={() => setActiveTab('tags')}
            className={`px-4 py-2 ${activeTab === 'tags' ? 'border-b-2 border-blue-500 text-blue-600' : 'text-gray-600'}`}
          >
            Tags
          </button>
          <button
            onClick={() => setActiveTab('comments')}
            className={`px-4 py-2 ${activeTab === 'comments' ? 'border-b-2 border-blue-500 text-blue-600' : 'text-gray-600'}`}
          >
            Comments
          </button>
        </div>

        {/* Details Tab */}
        {activeTab === 'details' && (
          <div className="space-y-4">
            <div>
              <h4 className="text-sm font-medium text-gray-500">Owner</h4>
              <p className="mt-1 text-sm text-gray-900">{file?.owner_email || 'Unknown'}</p>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <h4 className="text-sm font-medium text-gray-500">Size</h4>
                <p className="mt-1 text-sm text-gray-900">{file?.size ? `${(file.size / 1024).toFixed(2)} KB` : 'Unknown'}</p>
              </div>
              <div>
                <h4 className="text-sm font-medium text-gray-500">Version</h4>
                <p className="mt-1 text-sm text-gray-900">v{file?.version || '1'}</p>
              </div>
            </div>

            <div>
              <h4 className="text-sm font-medium text-gray-500">Lock Status</h4>
              {isLocked ? (
                <div className="mt-1 space-y-2">
                  <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-yellow-100 text-yellow-800">
                    Locked by {file?.lock_info?.user_email || 'Unknown'}
                  </span>
                  {isLockedByCurrentUser && (
                    <div className="text-xs text-gray-600 mt-1">
                      You locked this file. Click "Unlock File" below to unlock it.
                    </div>
                  )}
                  {!isLockedByCurrentUser && (
                    <div className="text-xs text-gray-600 mt-1">
                      This file is locked by another user. Only they can unlock it.
                    </div>
                  )}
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

            <div className="pt-2">
              <button
                onClick={async () => {
                  if (!showPreview) {
                    // Load preview info when opening
                    try {
                      setPreviewInfo(null) // Reset to show loading
                      const previewInfo = await filesApi.previewFile(file.id)
                      setPreviewInfo(previewInfo)
                    } catch (error) {
                      // Don't show error for 403 - it might be expected for locked files
                      if (error.response?.status !== 403) {
                        console.error('Failed to load preview:', error)
                      }
                      // Set a fallback preview URL
                      setPreviewInfo(`${apiClient.defaults.baseURL}/files/${file.id}/preview`)
                    }
                  }
                  setShowPreview((v) => !v)
                }}
                className="text-sm text-blue-600 hover:text-blue-800"
              >
                {showPreview ? 'Hide Preview' : 'Preview'}
              </button>
              {showPreview && (
                <div className="mt-2 border rounded p-2 max-h-96 overflow-auto">
                  {(() => {
                    // Check if previewInfo is loading or not set
                    if (!previewInfo) {
                      return (
                        <div className="text-center py-8">
                          <div className="inline-block animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-blue-500"></div>
                          <p className="mt-4 text-gray-600">Loading preview...</p>
                        </div>
                      )
                    }

                    const isOfficeDoc = file?.original_filename?.toLowerCase().match(/\.(doc|docx|ppt|pptx|xls|xlsx)$/)
                    const contentType = file?.content_type || ''
                    const isImage = contentType.startsWith('image/') || /\.(jpg|jpeg|png|gif|bmp|webp|svg)$/i.test(file?.original_filename || '')
                    const isPdf = contentType === 'application/pdf' || /\.pdf$/i.test(file?.original_filename || '')
                    const isText = contentType.startsWith('text/') || /\.(txt|md|json|xml|html|css|js|py|java|cpp|c|h)$/i.test(file?.original_filename || '')
                    
                    // Office document - show viewer options
                    if (isOfficeDoc && previewInfo && typeof previewInfo === 'object' && previewInfo.type === 'office' && previewInfo.google_viewer && previewInfo.office_viewer) {
                      // Check if URL is a local network IP (won't work with Google Docs Viewer)
                      const previewUrl = previewInfo.preview_url || ''
                      const isLocalIP = previewUrl && (
                        previewUrl.includes('localhost') ||
                        previewUrl.includes('127.0.0.1') ||
                        /172\.(1[6-9]|2[0-9]|3[01])\./.test(previewUrl) ||
                        /192\.168\./.test(previewUrl) ||
                        /10\./.test(previewUrl)
                      )
                      
                      return (
                        <div className="space-y-4">
                          {isLocalIP && (
                            <div className="bg-yellow-50 border border-yellow-200 rounded p-3">
                              <p className="text-sm text-yellow-800 mb-2">
                                <strong>⚠️ Local Network Detected:</strong> Google Docs Viewer and Office Online Viewer cannot access local network IPs. 
                                These viewers require publicly accessible URLs.
                              </p>
                              <p className="text-xs text-yellow-700">
                                Please download the file to view it, or access this application from a publicly accessible URL.
                              </p>
                            </div>
                          )}
                          <div className="text-sm text-gray-600 mb-2">
                            Choose a viewer for {file?.original_filename || 'this file'}:
                          </div>
                          <div className="flex gap-2 mb-4">
                            <button
                              onClick={() => setSelectedViewer('google')}
                              className={`px-3 py-1 rounded text-sm ${selectedViewer === 'google' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
                              disabled={isLocalIP}
                            >
                              Google Viewer {isLocalIP && '(Not available)'}
                            </button>
                            <button
                              onClick={() => setSelectedViewer('office')}
                              className={`px-3 py-1 rounded text-sm ${selectedViewer === 'office' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
                              disabled={isLocalIP}
                            >
                              Office Online {isLocalIP && '(Not available)'}
                            </button>
                            <button
                              onClick={() => setSelectedViewer('download')}
                              className={`px-3 py-1 rounded text-sm ${selectedViewer === 'download' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}
                            >
                              Download File
                            </button>
                          </div>
                          {selectedViewer === 'download' ? (
                            <div className="border rounded p-8 text-center bg-gray-50">
                              <p className="text-gray-600 mb-4">
                                Office documents cannot be previewed in the browser when using local network IPs.
                              </p>
                              <a
                                href={`${apiClient.defaults.baseURL}/files/${file.id}/download`}
                                download={file?.original_filename}
                                className="inline-block bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700"
                                onClick={async (e) => {
                                  e.preventDefault()
                                  try {
                                    const token = localStorage.getItem('token')
                                    if (!token) {
                                      toast.error('Please log in to download')
                                      return
                                    }
                                    const url = `${apiClient.defaults.baseURL}/files/${file.id}/download`
                                    const response = await fetch(url, {
                                      headers: {
                                        'Authorization': `Bearer ${token}`
                                      }
                                    })
                                    if (!response.ok) {
                                      throw new Error('Download failed')
                                    }
                                    const blob = await response.blob()
                                    const downloadUrl = window.URL.createObjectURL(blob)
                                    const a = document.createElement('a')
                                    a.href = downloadUrl
                                    a.download = file?.original_filename || 'download'
                                    document.body.appendChild(a)
                                    a.click()
                                    window.URL.revokeObjectURL(downloadUrl)
                                    document.body.removeChild(a)
                                    toast.success('Download started')
                                  } catch (err) {
                                    console.error('Download error:', err)
                                    toast.error('Failed to download file')
                                  }
                                }}
                              >
                                Download {file?.original_filename || 'File'}
                              </a>
                            </div>
                          ) : (
                            <div className="w-full h-96 border rounded overflow-hidden bg-gray-100 relative">
                              {isLocalIP ? (
                                <div className="absolute inset-0 flex items-center justify-center">
                                  <div className="text-center p-8">
                                    <p className="text-gray-600 mb-4">
                                      Online viewers cannot access local network IPs.
                                    </p>
                                    <button
                                      onClick={() => setSelectedViewer('download')}
                                      className="bg-blue-600 text-white px-6 py-2 rounded hover:bg-blue-700"
                                    >
                                      Download File Instead
                                    </button>
                                  </div>
                                </div>
                              ) : (
                                <>
                                  <iframe
                                    key={`${selectedViewer}-${previewInfo.preview_url}`}
                                    src={selectedViewer === 'google' ? previewInfo.google_viewer : previewInfo.office_viewer}
                                    className="w-full h-full"
                                    title="Office document preview"
                                    allow="fullscreen"
                                    sandbox="allow-same-origin allow-scripts allow-popups allow-forms allow-top-navigation"
                                    style={{ border: 'none' }}
                                    onError={(e) => {
                                      console.error('Iframe load error:', e)
                                      toast.error('Failed to load preview. Please try the other viewer or download the file.')
                                    }}
                                    onLoad={(e) => {
                                      console.log('Iframe loaded successfully')
                                    }}
                                  />
                                  <div className="absolute bottom-0 left-0 right-0 text-xs text-gray-500 p-2 bg-white border-t">
                                    {selectedViewer === 'google' 
                                      ? 'Loading Google Docs Viewer... If the document doesn\'t load, try the Office Online viewer or download the file.'
                                      : 'Loading Microsoft Office Online Viewer... If the document doesn\'t load, try the Google viewer or download the file.'}
                                  </div>
                                </>
                              )}
                            </div>
                          )}
                          {previewInfo.preview_url && (
                            <div className="mt-2 text-xs text-gray-500">
                              <span>Preview URL: </span>
                              <a 
                                href={previewInfo.preview_url} 
                                target="_blank" 
                                rel="noopener noreferrer"
                                className="text-blue-600 hover:underline break-all"
                                onClick={(e) => {
                                  // The preview_url should be the public preview URL (no auth needed)
                                  console.log('Opening preview URL:', previewInfo.preview_url)
                                  // Let the link open normally - it should work without auth
                                }}
                              >
                                Open preview in new tab
                              </a>
                              <span className="mx-2 text-gray-400">|</span>
                              <button
                                onClick={async (e) => {
                                  e.preventDefault()
                                  try {
                                    // Use the download endpoint with authentication
                                    const token = localStorage.getItem('token')
                                    if (!token) {
                                      toast.error('Please log in to download')
                                      return
                                    }
                                    const url = `${apiClient.defaults.baseURL}/files/${file.id}/download`
                                    const response = await fetch(url, {
                                      headers: {
                                        'Authorization': `Bearer ${token}`
                                      }
                                    })
                                    if (!response.ok) {
                                      throw new Error('Download failed')
                                    }
                                    const blob = await response.blob()
                                    const downloadUrl = window.URL.createObjectURL(blob)
                                    const a = document.createElement('a')
                                    a.href = downloadUrl
                                    a.download = file?.original_filename || 'download'
                                    document.body.appendChild(a)
                                    a.click()
                                    window.URL.revokeObjectURL(downloadUrl)
                                    document.body.removeChild(a)
                                    toast.success('Download started')
                                  } catch (err) {
                                    console.error('Download error:', err)
                                    toast.error('Failed to download file')
                                  }
                                }}
                                className="text-blue-600 hover:underline"
                              >
                                Download file
                              </button>
                            </div>
                          )}
                        </div>
                      )
                    } 
                    // Image files
                    else if (isImage) {
                      const previewUrl = typeof previewInfo === 'string' ? previewInfo : (previewInfo?.preview_url || `${apiClient.defaults.baseURL}/files/${file.id}/preview`)
                      return (
                        <div className="text-center">
                          <img src={previewUrl} alt="preview" className="max-w-full max-h-80 object-contain mx-auto" />
                        </div>
                      )
                    } 
                    // PDF files
                    else if (isPdf) {
                      const previewUrl = typeof previewInfo === 'string' ? previewInfo : (previewInfo?.preview_url || `${apiClient.defaults.baseURL}/files/${file.id}/preview`)
                      return (
                        <iframe 
                          src={previewUrl} 
                          className="w-full h-80 border rounded" 
                          title="PDF preview"
                          style={{ minHeight: '500px' }}
                        />
                      )
                    }
                    // Text files
                    else if (isText) {
                      const previewUrl = typeof previewInfo === 'string' ? previewInfo : (previewInfo?.preview_url || `${apiClient.defaults.baseURL}/files/${file.id}/preview`)
                      return (
                        <iframe 
                          src={previewUrl} 
                          className="w-full h-80 border rounded" 
                          title="Text preview"
                          style={{ minHeight: '400px' }}
                        />
                      )
                    } 
                    // Fallback: show download option or error message
                    else {
                      // If it's an Office doc but previewInfo is not properly formatted, show error
                      if (isOfficeDoc) {
                        return (
                          <div className="text-center py-8">
                            <p className="text-red-600 mb-4">Failed to load preview</p>
                            <p className="text-sm text-gray-500 mb-4">
                              The preview service may be unavailable. Please try downloading the file or contact support.
                            </p>
                            <div className="space-y-2">
                              <a 
                                href={`${apiClient.defaults.baseURL}/files/${file.id}/download`} 
                                target="_blank" 
                                rel="noopener noreferrer"
                                className="block text-blue-600 hover:underline"
                              >
                                Download file
                              </a>
                              <button
                                onClick={() => {
                                  setPreviewInfo(null)
                                  handlePreview()
                                }}
                                className="text-blue-600 hover:underline"
                              >
                                Retry preview
                              </button>
                            </div>
                          </div>
                        )
                      }
                      
                      const previewUrl = typeof previewInfo === 'string' ? previewInfo : (previewInfo?.preview_url || `${apiClient.defaults.baseURL}/files/${file.id}/preview`)
                      return (
                        <div className="text-center py-8">
                          <p className="text-gray-600 mb-4">Preview not available for this file type</p>
                          <p className="text-sm text-gray-500 mb-4">Please download the file to view it</p>
                          <a 
                            href={previewUrl} 
                            target="_blank" 
                            rel="noopener noreferrer"
                            className="text-blue-600 hover:underline"
                          >
                            Open file in new tab
                          </a>
                        </div>
                      )
                    }
                  })()}
                </div>
              )}
            </div>

            <div className="flex flex-wrap gap-2 pt-4">
              {/* Show Preview button for all shared files (read or write) */}
              {isShared && (
                <button
                  onClick={handlePreview}
                  className="flex-1 bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700"
                >
                  Preview
                </button>
              )}
              
              {/* Show Download button for:
                  - Own files (always show for owner)
                  - Admin viewing any file (always show for admin)
                  - Shared files with write permission (requires user's write passkey) */}
              {(isOwner || isAdmin || (isShared && fileSharePermission === 'write')) ? (
                <button
                  onClick={() => {
                    // For shared files with write permission, prompt for passkey
                    if (isShared && fileSharePermission === 'write') {
                      setPendingAction('download-shared')
                      setShowPasswordPrompt(true)
                    } else {
                      handleDownload()
                    }
                  }}
                  className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700"
                >
                  Download
                </button>
              ) : null}

              {!isLocked && user && (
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

            {(isOwner || isAdmin) && (
              <div className="mt-4 border-t pt-4">
                <h4 className="text-sm font-medium text-gray-700 mb-2">Share</h4>
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    {isAdmin && users.length > 0 ? (
                      <div className="flex-1 relative">
                        <button
                          type="button"
                          onClick={() => setShowUserSelector(!showUserSelector)}
                          className="w-full border border-gray-300 rounded px-3 py-2 text-left flex items-center justify-between bg-white"
                        >
                          <span className={selectedUserEmails.length > 0 ? 'text-gray-900' : 'text-gray-500'}>
                            {selectedUserEmails.length > 0 
                              ? `${selectedUserEmails.length} user${selectedUserEmails.length > 1 ? 's' : ''} selected`
                              : 'Select user(s)...'}
                          </span>
                          <span className="text-gray-500">▼</span>
                        </button>
                        {showUserSelector && (
                          <>
                            <div 
                              className="fixed inset-0 z-10" 
                              onClick={() => setShowUserSelector(false)}
                            ></div>
                            <div className="absolute z-20 w-full mt-1 bg-white border border-gray-300 rounded shadow-lg max-h-64 overflow-y-auto">
                              <div className="p-2 border-b">
                                <button
                                  type="button"
                                  onClick={() => {
                                    setSelectedUserEmails([])
                                    setSharePublic(false)
                                  }}
                                  className="text-xs text-blue-600 hover:underline"
                                >
                                  Clear all
                                </button>
                                <button
                                  type="button"
                                  onClick={() => {
                                    const allEmails = users
                                      .filter(u => u.email !== user?.email)
                                      .map(u => u.email)
                                    setSelectedUserEmails(allEmails)
                                    setSharePublic(false)
                                  }}
                                  className="text-xs text-blue-600 hover:underline ml-3"
                                >
                                  Select all
                                </button>
                              </div>
                              {users
                                .filter(u => u.email !== user?.email) // Don't show current user
                                .map((u) => (
                                  <label
                                    key={u.id}
                                    className="flex items-center px-3 py-2 hover:bg-gray-100 cursor-pointer"
                                  >
                                    <input
                                      type="checkbox"
                                      checked={selectedUserEmails.includes(u.email)}
                                      onChange={(e) => {
                                        if (e.target.checked) {
                                          setSelectedUserEmails([...selectedUserEmails, u.email])
                                          setSharePublic(false)
                                        } else {
                                          setSelectedUserEmails(selectedUserEmails.filter(email => email !== u.email))
                                        }
                                      }}
                                      className="mr-2"
                                    />
                                    <span>{u.email} {u.is_admin && <span className="text-xs text-blue-600">(Admin)</span>}</span>
                                  </label>
                                ))}
                            </div>
                          </>
                        )}
                      </div>
                    ) : (
                      <input
                        type="email"
                        placeholder="Share with email (optional)"
                        value={shareEmail}
                        onChange={(e) => setShareEmail(e.target.value)}
                        className="border border-gray-300 rounded px-3 py-2 flex-1"
                      />
                    )}
                    <select value={sharePermission} onChange={(e) => setSharePermission(e.target.value)} className="border border-gray-300 rounded px-2 py-2">
                      <option value="read">Read</option>
                      <option value="write">Write</option>
                      <option value="delete">Delete</option>
                    </select>
                  </div>
                  <div className="flex items-center gap-2">
                    <label className="flex items-center gap-1 text-sm">
                      <input 
                        type="checkbox" 
                        checked={sharePublic} 
                        onChange={(e) => {
                          setSharePublic(e.target.checked)
                          if (e.target.checked) {
                            setShareEmail('')
                            setSelectedUserEmails([]) // Clear selected users when public link is enabled
                          }
                        }} 
                      />
                      Public link
                    </label>
                    <button
                      className="bg-gray-800 text-white px-3 py-2 rounded hover:bg-gray-900"
                      onClick={async () => {
                        try {
                          // If admin and multiple users selected, create shares for each user
                          if (isAdmin && selectedUserEmails.length > 0) {
                            const sharePromises = selectedUserEmails.map(email =>
                              sharingApi.createShare({
                                fileId: file.id,
                                sharedWithEmail: email,
                                permission: sharePermission,
                                isPublic: false,
                              })
                            )
                            const results = await Promise.all(sharePromises)
                            toast.success(`Shared with ${selectedUserEmails.length} user(s)`)
                            setSelectedUserEmails([])
                          } else if (sharePublic) {
                            // Public share
                            const res = await sharingApi.createShare({
                              fileId: file.id,
                              sharedWithEmail: null,
                              permission: sharePermission,
                              isPublic: true,
                            })
                            if (res.share_token) {
                              const link = `${window.location.origin}/share/${res.share_token}`
                              setShareLink(link)
                              navigator.clipboard.writeText(link).catch(() => {})
                              toast.success('Share link created and copied!')
                            } else {
                              toast.success('Share created')
                            }
                          } else if (shareEmail) {
                            // Single user share (non-admin)
                            const res = await sharingApi.createShare({
                              fileId: file.id,
                              sharedWithEmail: shareEmail,
                              permission: sharePermission,
                              isPublic: false,
                            })
                            toast.success('Share created')
                            setShareEmail('')
                          } else {
                            toast.error('Please select at least one user or enable public link')
                            return
                          }
                          setSharePublic(false)
                          onAction() // Refresh file list
                        } catch (e) {
                          toast.error(e.response?.data?.detail || 'Failed to create share')
                        }
                      }}
                    >
                      Create Share
                    </button>
                  </div>
                  {shareLink && (
                    <div className="mt-2 text-sm p-2 bg-gray-50 rounded">
                      <div className="font-medium mb-1">Share Link:</div>
                      <a href={shareLink} className="text-blue-600 break-all" target="_blank" rel="noreferrer">{shareLink}</a>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Tags Tab */}
        {activeTab === 'tags' && (
          <div className="space-y-4">
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Current Tags</h4>
              <div className="flex flex-wrap gap-2">
                {tags.map(tag => (
                  <span
                    key={tag.id}
                    className="inline-flex items-center px-3 py-1 rounded-full text-sm"
                    style={{ backgroundColor: `${tag.color}20`, color: tag.color }}
                  >
                    {tag.name}
                    {(isOwner || isAdmin) && (
                      <button
                        onClick={() => handleRemoveTag(tag.id)}
                        className="ml-2 text-xs hover:font-bold"
                      >
                        ×
                      </button>
                    )}
                  </span>
                ))}
              </div>
            </div>

            {(isOwner || isAdmin) && (
              <>
                <div>
                  <h4 className="text-sm font-medium text-gray-700 mb-2">Add Tag</h4>
                  <div className="flex gap-2">
                    <select
                      className="border border-gray-300 rounded px-3 py-2 flex-1"
                      onChange={(e) => {
                        if (e.target.value) {
                          handleAddTag(e.target.value)
                          e.target.value = ''
                        }
                      }}
                    >
                      <option value="">Select a tag...</option>
                      {availableTags.filter(t => !tags.some(ft => ft.id === t.id)).map(tag => (
                        <option key={tag.id} value={tag.id}>{tag.name}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <h4 className="text-sm font-medium text-gray-700 mb-2">Create New Tag</h4>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      placeholder="Tag name"
                      value={newTagName}
                      onChange={(e) => setNewTagName(e.target.value)}
                      className="border border-gray-300 rounded px-3 py-2 flex-1"
                    />
                    <input
                      type="color"
                      value={newTagColor}
                      onChange={(e) => setNewTagColor(e.target.value)}
                      className="border border-gray-300 rounded"
                    />
                    <button
                      onClick={handleCreateTag}
                      className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                    >
                      Create
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* Comments Tab */}
        {activeTab === 'comments' && (
          <div className="space-y-4">
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-2">Comments</h4>
              <div className="space-y-4 max-h-96 overflow-y-auto">
                {comments.length === 0 ? (
                  <p className="text-sm text-gray-500">No comments yet</p>
                ) : (
                  renderComments(comments)
                )}
              </div>
            </div>

            <div className="border-t pt-4">
              {replyingTo && (
                <div className="mb-2 text-sm text-gray-600">
                  Replying to comment... <button onClick={() => setReplyingTo(null)} className="text-blue-600">Cancel</button>
                </div>
              )}
              <textarea
                value={newComment}
                onChange={(e) => setNewComment(e.target.value)}
                placeholder="Add a comment..."
                className="w-full border border-gray-300 rounded px-3 py-2"
                rows="3"
              />
              <button
                onClick={handleAddComment}
                className="mt-2 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
              >
                Post Comment
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Password Prompt Modal */}
      {showPasswordPrompt && (
        <div 
          className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-[60] flex items-center justify-center"
          onClick={(e) => {
            // Close password prompt when clicking backdrop, but prevent closing main modal
            e.stopPropagation()
            setShowPasswordPrompt(false)
            setPassword('')
            setDurationHours(5)
            setPendingAction(null)
          }}
        >
          <div 
            className="relative bg-white p-6 rounded-lg shadow-xl w-full max-w-md"
            onClick={(e) => {
              // Prevent closing when clicking inside the modal content
              e.stopPropagation()
            }}
          >
            <h3 className="text-lg font-bold text-gray-900 mb-4">
              {pendingAction === 'lock' ? 'Lock File' : 
               pendingAction === 'unlock' ? 'Unlock File' :
               pendingAction === 'download' ? 'Download File' :
               pendingAction === 'delete' ? 'Delete File' :
               'Access File'}
            </h3>
            <p className="text-sm text-gray-600 mb-4">
              {pendingAction === 'lock' && 'Please enter a password for this file and select lock duration. This password will be required to unlock or access this file.'}
              {pendingAction === 'unlock' && 'Please enter the file lock password to unlock this file.'}
              {pendingAction === 'download' && 'This file is locked. Please enter the file lock password to download it.'}
              {pendingAction === 'download-shared' && 'This file is shared with write permission. Please enter your write passkey to download it.'}
              {pendingAction === 'preview' && 'This file is locked. Please enter the file lock password to preview it.'}
              {pendingAction === 'delete' && 'A write passkey is required to delete files. Please enter your write passkey.'}
            </p>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                {pendingAction === 'delete' || pendingAction === 'download-shared' ? 'Write Passkey' : pendingAction === 'lock' ? 'File Lock Password' : 'File Lock Password'}
              </label>
              <input
                type={pendingAction === 'delete' || pendingAction === 'download-shared' ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    confirmLockAction()
                  }
                }}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder={pendingAction === 'delete' || pendingAction === 'download-shared' ? 'Enter your write passkey' : pendingAction === 'lock' ? 'Enter password for this file' : 'Enter file lock password'}
                autoFocus
              />
              {pendingAction === 'lock' && (
                <p className="text-xs text-gray-500 mt-1">
                  This password is specific to this file. Remember it to unlock or access this file later.
                </p>
              )}
              {pendingAction === 'download-shared' && (
                <p className="text-xs text-gray-500 mt-1">
                  Contact the admin to get your write passkey if you don't have one.
                </p>
              )}
            </div>
            {pendingAction === 'lock' && (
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
                  The file will remain locked for {durationHours} hour{durationHours !== 1 ? 's' : ''} ({durationHours < 24 ? `${durationHours} hour${durationHours !== 1 ? 's' : ''}` : `${Math.round(durationHours / 24)} day${Math.round(durationHours / 24) !== 1 ? 's' : ''}`})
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
