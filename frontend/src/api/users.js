import apiClient from './client'

export const listUsers = async () => {
  const response = await apiClient.get('/users/')
  return response.data
}

export const getUserPasskey = async (userId) => {
  const response = await apiClient.get(`/users/${userId}/passkey`)
  return response.data
}

export const setUserPasskey = async (userId, passkey = null) => {
  const response = await apiClient.post(`/users/${userId}/passkey`, {
    user_id: userId,
    passkey: passkey
  })
  return response.data
}

