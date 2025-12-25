import apiClient from './client'

export const getMetrics = async (allUsers = false) => {
  const params = allUsers ? { all_users: true } : {}
  const response = await apiClient.get('/metrics/', { params })
  return response.data
}
