import apiClient from './client'

export const getMyQuota = async () => {
  const response = await apiClient.get('/quota/me')
  return response.data
}

export const getUserQuota = async (userId) => {
  const response = await apiClient.get(`/quota/users/${userId}`)
  return response.data
}

export const setUserQuota = async (userId, quotaBytes) => {
  const response = await apiClient.post(`/quota/users/${userId}`, {
    quota_bytes: quotaBytes
  })
  return response.data
}

