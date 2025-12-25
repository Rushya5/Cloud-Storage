import apiClient from './client'

export const getMyActivities = async (limit = 50) => {
  const response = await apiClient.get(`/activity/me?limit=${limit}`)
  return response.data
}

export const getRecentActivities = async (limit = 100) => {
  const response = await apiClient.get(`/activity/recent?limit=${limit}`)
  return response.data
}

export const getResourceActivities = async (resourceType, resourceId) => {
  const response = await apiClient.get(`/activity/resource/${resourceType}/${resourceId}`)
  return response.data
}

