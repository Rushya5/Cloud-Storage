import apiClient from './client'

export const uploadFile = async (file, compress = false, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)
  
  const response = await apiClient.post(`/files/upload?compress=${compress}`, formData, {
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

export const getFiles = async (allFiles = false) => {
  const response = await apiClient.get(`/files/?all_files=${allFiles}`)
  return response.data
}

export const getFileMetadata = async (fileId) => {
  const response = await apiClient.get(`/files/${fileId}`)
  return response.data
}

export const downloadFile = async (fileId) => {
  const response = await apiClient.get(`/files/${fileId}/download`, {
    responseType: 'blob',
  })
  return response.data
}

export const deleteFile = async (fileId) => {
  const response = await apiClient.delete(`/files/${fileId}`)
  return response.data
}

export const getFileVersions = async (fileId) => {
  const response = await apiClient.get(`/files/${fileId}/versions`)
  return response.data
}

export const createNewVersion = async (fileId, file) => {
  const formData = new FormData()
  formData.append('file', file)
  
  const response = await apiClient.post(`/files/${fileId}/versions`, formData, {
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
