import apiClient from './client'

export const getMetrics = async () => {
  const response = await apiClient.get('/metrics/')
  return response.data
}
