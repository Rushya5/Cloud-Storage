import apiClient from './client'

export const createFolder = async ({ name, parentId = null }) => {
  const response = await apiClient.post('/folders/', { name, parent_id: parentId })
  return response.data
}

export const listFolders = async ({ parentId = null } = {}) => {
  const params = new URLSearchParams()
  if (parentId) params.append('parent_id', parentId)
  const response = await apiClient.get(`/folders/${params.toString() ? `?${params.toString()}` : ''}`)
  return response.data
}

export const getFolder = async (folderId) => {
  const response = await apiClient.get(`/folders/${folderId}`)
  return response.data
}

export const updateFolder = async (folderId, { name, parentId = null }) => {
  const response = await apiClient.put(`/folders/${folderId}`, { name, parent_id: parentId })
  return response.data
}

export const deleteFolder = async (folderId) => {
  const response = await apiClient.delete(`/folders/${folderId}`)
  return response.data
}

export const getFolderPath = async (folderId) => {
  const response = await apiClient.get(`/folders/${folderId}/path`)
  return response.data
}

