import apiClient from './client'

export const createComment = async (fileId, content, parentId = null) => {
  const response = await apiClient.post(`/comments/files/${fileId}`, {
    content,
    parent_id: parentId
  })
  return response.data
}

export const getFileComments = async (fileId) => {
  const response = await apiClient.get(`/comments/files/${fileId}`)
  return response.data
}

export const updateComment = async (commentId, content) => {
  const response = await apiClient.put(`/comments/${commentId}`, { content })
  return response.data
}

export const deleteComment = async (commentId) => {
  const response = await apiClient.delete(`/comments/${commentId}`)
  return response.data
}

