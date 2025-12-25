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

export const verifyEmail = async (token) => {
  const response = await apiClient.post('/auth/verify-email', { token })
  return response.data
}

export const resendVerification = async (email) => {
  const response = await apiClient.post('/auth/resend-verification', { email })
  return response.data
}

export const forgotPassword = async (email) => {
  const response = await apiClient.post('/auth/forgot-password', { email })
  return response.data
}

export const resetPassword = async (token, newPassword) => {
  const response = await apiClient.post('/auth/reset-password', {
    token,
    new_password: newPassword
  })
  return response.data
}

export const setup2FA = async () => {
  const response = await apiClient.post('/auth/2fa/setup')
  return response.data
}

export const enable2FA = async (code) => {
  const response = await apiClient.post('/auth/2fa/enable', { code })
  return response.data
}

export const enable2FAWithSecret = async (secret, code) => {
  const response = await apiClient.post('/auth/2fa/enable-with-secret', {
    secret,
    code
  })
  return response.data
}

export const disable2FA = async (code) => {
  const response = await apiClient.post('/auth/2fa/disable', { code })
  return response.data
}

export const get2FAStatus = async () => {
  const response = await apiClient.get('/auth/2fa/status')
  return response.data
}

export const loginWith2FA = async (email, password, code) => {
  const response = await apiClient.post('/auth/login/2fa', {
    email,
    password,
    code
  })
  return response.data
}

export const setLockPassword = async (lockPassword, confirmLockPassword) => {
  const response = await apiClient.post('/auth/lock-password/set', {
    lock_password: lockPassword,
    confirm_lock_password: confirmLockPassword
  })
  return response.data
}
