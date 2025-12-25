import apiClient from './client'

export const findDuplicates = async (userOnly = true) => {
  const response = await apiClient.get(`/duplicates/?user_only=${userOnly}`)
  return response.data
}

export const getDuplicateStats = async (userOnly = true) => {
  const response = await apiClient.get(`/duplicates/stats?user_only=${userOnly}`)
  return response.data
}

export const deduplicateFiles = async (checksum, keepFileId) => {
  const response = await apiClient.post(`/duplicates/deduplicate?checksum=${encodeURIComponent(checksum)}&keep_file_id=${encodeURIComponent(keepFileId)}`)
  return response.data
}

