import apiClient from './client'

export const acquireLock = async (fileId, password, durationHours = null) => {
  const payload = { file_id: fileId, password }
  if (durationHours !== null && durationHours !== undefined) {
    payload.duration_hours = durationHours
  }
  const response = await apiClient.post('/locks/acquire', payload)
  return response.data
}

export const releaseLock = async (fileId, password) => {
  const response = await apiClient.post('/locks/release', { file_id: fileId, password })
  return response.data
}

export const forceReleaseLock = async (fileId) => {
  const response = await apiClient.post('/locks/force-release', { file_id: fileId })
  return response.data
}

export const getAllLocks = async () => {
  const response = await apiClient.get('/locks/')
  return response.data
}

export const getLockStatus = async (fileId) => {
  const response = await apiClient.get(`/locks/${fileId}`)
  return response.data
}

// Folder lock functions
export const acquireFolderLock = async (folderId, password, durationHours = null) => {
  const payload = { folder_id: folderId, password }
  if (durationHours !== null && durationHours !== undefined) {
    payload.duration_hours = durationHours
  }
  const response = await apiClient.post('/locks/folders/acquire', payload)
  return response.data
}

export const releaseFolderLock = async (folderId, password) => {
  const response = await apiClient.post('/locks/folders/release', { folder_id: folderId, password })
  return response.data
}

export const forceReleaseFolderLock = async (folderId) => {
  const response = await apiClient.post('/locks/folders/force-release', { folder_id: folderId })
  return response.data
}

export const getFolderLockStatus = async (folderId) => {
  const response = await apiClient.get(`/locks/folders/${folderId}`)
  return response.data
}
