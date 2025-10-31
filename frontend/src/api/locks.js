import apiClient from './client'

export const acquireLock = async (fileId) => {
  const response = await apiClient.post('/locks/acquire', { file_id: fileId })
  return response.data
}

export const releaseLock = async (fileId) => {
  const response = await apiClient.post('/locks/release', { file_id: fileId })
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
