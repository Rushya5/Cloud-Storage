import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    // Handle blob error responses (for file downloads)
    if (error.response?.data instanceof Blob && error.response.status >= 400) {
      try {
        const text = await error.response.data.text()
        const jsonError = JSON.parse(text)
        error.response.data = jsonError
      } catch (e) {
        // If parsing fails, create a generic error structure
        error.response.data = {
          detail: error.response.status === 403 ? 'Access denied' : 'Request failed'
        }
      }
    }

    if (error.response?.status === 401) {
      // Don't redirect to login if it's a password verification error (for lock operations)
      // These errors have specific detail messages
      const errorDetail = error.response?.data?.detail || ''
      const isPasswordError = errorDetail.toLowerCase().includes('password') || 
                             errorDetail.toLowerCase().includes('invalid password')
      
      // Don't redirect for password verification errors - let the component handle them
      if (isPasswordError) {
        return Promise.reject(error)
      }
      
      // Check if it's a token validation error (not just any 401)
      // Only redirect if the error indicates token is invalid/expired
      const isTokenError = errorDetail.toLowerCase().includes('token') ||
                          errorDetail.toLowerCase().includes('expired') ||
                          errorDetail.toLowerCase().includes('invalid') ||
                          errorDetail.toLowerCase().includes('credentials') ||
                          errorDetail === '' // Empty detail often means token issue
      
      // Only redirect for clear token expiration/invalid errors
      if (isTokenError && !errorDetail.toLowerCase().includes('password')) {
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        window.location.href = '/login'
        return Promise.reject(error)
      }
      
      // For other 401 errors, don't redirect - let component handle
      return Promise.reject(error)
    }
    
    // Don't redirect for 403 errors - let components handle them
    // This includes: locked files, passkey errors, permission errors, etc.
    // Only redirect to login if it's a clear authentication issue (not authorization)
    if (error.response?.status === 403) {
      const errorDetail = error.response?.data?.detail || ''
      // Check if it's an authentication issue (token invalid) vs authorization (permission denied)
      // If the error mentions passkey, password, locked, or access denied, it's authorization, not authentication
      const isAuthorizationError = errorDetail.toLowerCase().includes('passkey') ||
                                   errorDetail.toLowerCase().includes('password') ||
                                   errorDetail.toLowerCase().includes('locked') ||
                                   errorDetail.toLowerCase().includes('access denied') ||
                                   errorDetail.toLowerCase().includes('permission')
      
      // Only redirect if it's NOT an authorization error (i.e., it's an authentication issue)
      if (!isAuthorizationError) {
        // This might be a token issue, but let's be safe and not redirect
        // Most 403s are authorization issues, not authentication
        return Promise.reject(error)
      }
    }
    
    return Promise.reject(error)
  }
)

export default apiClient
export { API_URL }
