import apiClient from './client'

export const uploadFile = async (file, compress = false, passkey = null, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)
  
  const params = new URLSearchParams()
  params.append('compress', compress)
  if (passkey) params.append('passkey', passkey)
  
  const response = await apiClient.post(`/files/upload?${params.toString()}`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress) {
        const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        onProgress(percentCompleted)
      }
    },
  })
  return response.data
}

export const getFiles = async ({ allFiles = false, folderId, shared = false } = {}) => {
  const params = new URLSearchParams()
  if (allFiles) params.append('all_files', 'true')
  if (folderId) params.append('folder_id', folderId)
  if (shared) params.append('shared', 'true')
  const qs = params.toString()
  const response = await apiClient.get(`/files/${qs ? `?${qs}` : ''}`)
  return response.data
}

export const searchFiles = async ({ q, fileType, folderId, sortBy = 'name', sortOrder = 'asc' } = {}) => {
  const params = new URLSearchParams()
  if (q) params.append('q', q)
  if (fileType) params.append('file_type', fileType)
  if (folderId) params.append('folder_id', folderId)
  if (sortBy) params.append('sort_by', sortBy)
  if (sortOrder) params.append('sort_order', sortOrder)
  const response = await apiClient.get(`/files/search?${params.toString()}`)
  return response.data
}

export const getFileMetadata = async (fileId) => {
  const response = await apiClient.get(`/files/${fileId}`)
  return response.data
}

export const downloadFile = async (fileId, password = null, passkey = null) => {
  const params = new URLSearchParams()
  if (password) params.append('password', password)
  if (passkey) params.append('passkey', passkey)
  const queryString = params.toString()
  const response = await apiClient.get(`/files/${fileId}/download${queryString ? `?${queryString}` : ''}`, {
    responseType: 'blob',
  })
  return response.data
}

export const verifyFileAccess = async (fileId, password) => {
  const response = await apiClient.post(`/files/${fileId}/verify-access`, { password })
  return response.data
}

export const deleteFile = async (fileId, passkey = null) => {
  const params = passkey ? `?passkey=${encodeURIComponent(passkey)}` : ''
  const response = await apiClient.delete(`/files/${fileId}${params}`)
  return response.data
}

export const bulkDelete = async (fileIds) => {
  const response = await apiClient.post(`/files/bulk-delete`, { file_ids: fileIds })
  return response.data
}

export const bulkMove = async (fileIds, folderId) => {
  const response = await apiClient.post(`/files/bulk-move`, { file_ids: fileIds, folder_id: folderId || null })
  return response.data
}

export const getFileVersions = async (fileId) => {
  const response = await apiClient.get(`/files/${fileId}/versions`)
  return response.data
}

export const createNewVersion = async (fileId, file, passkey = null) => {
  const formData = new FormData()
  formData.append('file', file)
  
  const params = passkey ? `?passkey=${encodeURIComponent(passkey)}` : ''
  const response = await apiClient.post(`/files/${fileId}/versions${params}`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

export const restoreVersion = async (fileId, versionNumber) => {
  const response = await apiClient.post(`/files/${fileId}/versions/${versionNumber}/restore`)
  return response.data
}

export const previewFile = async (fileId, password = null) => {
  // For Office documents, get preview info with viewer URLs
  // For other files, the backend returns the file directly (binary/text)
  const params = password ? `?password=${encodeURIComponent(password)}` : ''
  const previewUrl = `${apiClient.defaults.baseURL}/files/${fileId}/preview${params}`
  
  try {
    // Use blob response type to handle both JSON and binary responses
    const response = await apiClient.get(`/files/${fileId}/preview${params}`, {
      responseType: 'blob',
      headers: {
        'Accept': 'application/json, */*'
      }
    })
    
    // Check content-type to determine if it's JSON
    const contentType = response.headers['content-type'] || ''
    
    if (contentType.includes('application/json')) {
      // It's JSON - parse it (for Office documents)
      const text = await response.data.text()
      const jsonData = JSON.parse(text)
      
      // Check if it's Office document info
      if (jsonData && typeof jsonData === 'object' && jsonData.type === 'office') {
        return jsonData
      }
    }
    
    // For binary responses (images, PDFs, text), return URL for direct access
    // The blob response means it's a file, not JSON
    return previewUrl
  } catch (error) {
    // Check if it's a real HTTP error (4xx/5xx)
    if (error.response) {
      // Try to parse error response if it's JSON
      if (error.response.data instanceof Blob) {
        try {
          const text = await error.response.data.text()
          const errorData = JSON.parse(text)
          error.response.data = errorData
        } catch (e) {
          // Not JSON, keep original error
        }
      }
      // Real HTTP error - throw it so the component can handle it
      throw error
    }
    
    // For other errors (network, etc.), return URL as fallback
    console.warn('Preview error, using direct URL as fallback:', error.message)
    return previewUrl
  }
}

export const getRecentFiles = async (limit = 20) => {
  const response = await apiClient.get(`/files/recent?limit=${limit}`)
  return response.data
}
