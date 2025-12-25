import apiClient from './client'

export const createShare = async ({ fileId, sharedWithEmail, permission = 'read', isPublic = false, expiresInDays = null }) => {
  const payload = {
    file_id: fileId,
    shared_with_email: sharedWithEmail || null,
    permission,
    is_public: isPublic,
    expires_in_days: expiresInDays,
  }
  const response = await apiClient.post('/shares/', payload)
  return response.data
}

export const listFileShares = async (fileId) => {
  const response = await apiClient.get(`/shares/file/${fileId}`)
  return response.data
}

export const getSharedWithMe = async () => {
  const response = await apiClient.get('/shares/shared-with-me')
  return response.data // Returns full file metadata, not just IDs
}

export const getShareByToken = async (token) => {
  const response = await apiClient.get(`/shares/token/${token}`)
  return response.data
}

export const deleteShare = async (shareId) => {
  const response = await apiClient.delete(`/shares/${shareId}`)
  return response.data
}

