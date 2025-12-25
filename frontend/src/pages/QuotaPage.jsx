import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import Navbar from '../components/Navbar'
import * as quotaApi from '../api/quota'
import toast from 'react-hot-toast'

export default function QuotaPage() {
  const { user } = useAuth()
  const [quota, setQuota] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadQuota()
  }, [])

  const loadQuota = async () => {
    setLoading(true)
    try {
      const data = await quotaApi.getMyQuota()
      setQuota(data)
    } catch (error) {
      toast.error('Failed to load quota information')
    } finally {
      setLoading(false)
    }
  }

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  const usagePercent = quota ? (quota.usage_percent || 0) : 0
  const getColor = () => {
    if (usagePercent < 70) return 'bg-green-500'
    if (usagePercent < 90) return 'bg-yellow-500'
    return 'bg-red-500'
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Storage Quota</h1>
          <p className="mt-2 text-sm text-gray-600">Your storage usage and limits</p>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading quota information...</p>
          </div>
        ) : quota ? (
          <div className="bg-white shadow rounded-lg p-6">
            <div className="mb-6">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-medium text-gray-700">Storage Usage</span>
                <span className="text-sm font-medium text-gray-900">
                  {usagePercent.toFixed(1)}%
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-4">
                <div
                  className={`h-4 rounded-full ${getColor()}`}
                  style={{ width: `${Math.min(usagePercent, 100)}%` }}
                ></div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-sm text-gray-600">Used</p>
                <p className="text-2xl font-bold text-gray-900">{formatBytes(quota.used_bytes)}</p>
              </div>
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-sm text-gray-600">Available</p>
                <p className="text-2xl font-bold text-gray-900">{formatBytes(quota.available_bytes)}</p>
              </div>
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="text-sm text-gray-600">Total Quota</p>
                <p className="text-2xl font-bold text-gray-900">
                  {quota.quota_bytes === -1 ? 'Unlimited' : formatBytes(quota.quota_bytes)}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div className="text-center py-12">
            <p className="text-gray-500">No quota information available</p>
          </div>
        )}
      </div>
    </div>
  )
}

