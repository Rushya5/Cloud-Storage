import apiClient from './client'

export const signup = async (email, password) => {
  const response = await apiClient.post('/auth/signup', { email, password })
  return response.data
}

export const login = async (email, password) => {
  const response = await apiClient.post('/auth/login', { email, password })
  return response.data
}

export const logout = async () => {
  const response = await apiClient.post('/auth/logout')
  return response.data
}
