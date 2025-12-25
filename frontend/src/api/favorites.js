import apiClient from './client'

export const addFavorite = async (fileId) => {
  const response = await apiClient.post(`/favorites/files/${fileId}`)
  return response.data
}

export const removeFavorite = async (fileId) => {
  const response = await apiClient.delete(`/favorites/files/${fileId}`)
  return response.data
}

export const getFavorites = async () => {
  const response = await apiClient.get('/favorites')
  return response.data
}

