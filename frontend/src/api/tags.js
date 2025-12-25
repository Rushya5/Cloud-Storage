import apiClient from './client'

export const createTag = async (name, color = '#3B82F6') => {
  const response = await apiClient.post('/tags', { name, color })
  return response.data
}

export const listTags = async () => {
  const response = await apiClient.get('/tags')
  return response.data
}

export const getTag = async (tagId) => {
  const response = await apiClient.get(`/tags/${tagId}`)
  return response.data
}

export const deleteTag = async (tagId) => {
  const response = await apiClient.delete(`/tags/${tagId}`)
  return response.data
}

export const addTagToFile = async (fileId, tagId) => {
  const response = await apiClient.post(`/tags/files/${fileId}`, { tag_id: tagId })
  return response.data
}

export const removeTagFromFile = async (fileId, tagId) => {
  const response = await apiClient.delete(`/tags/files/${fileId}/${tagId}`)
  return response.data
}

export const getFileTags = async (fileId) => {
  const response = await apiClient.get(`/tags/files/${fileId}`)
  return response.data
}

