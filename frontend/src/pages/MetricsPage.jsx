import { useState, useEffect } from 'react'
import { getMetrics } from '../api/metrics'
import toast from 'react-hot-toast'
import Navbar from '../components/Navbar'
import { useAuth } from '../contexts/AuthContext'

export default function MetricsPage() {
  const { user } = useAuth()
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [showAllUsers, setShowAllUsers] = useState(false)

  const loadMetrics = async () => {
    try {
      const data = await getMetrics(user?.is_admin && showAllUsers)
      setMetrics(data)
    } catch (error) {
      toast.error('Failed to load metrics')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMetrics()
    const interval = setInterval(loadMetrics, 5000)
    return () => clearInterval(interval)
  }, [showAllUsers])

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading metrics...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8 flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Performance Metrics</h1>
            <p className="mt-2 text-sm text-gray-600">
              {showAllUsers && user?.is_admin 
                ? 'System-wide performance and usage statistics (All Users)'
                : 'Your personal performance and usage statistics'}
            </p>
          </div>
          {user?.is_admin && (
            <label className="flex items-center space-x-2 cursor-pointer">
              <input
                type="checkbox"
                checked={showAllUsers}
                onChange={(e) => setShowAllUsers(e.target.checked)}
                className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">Show all users</span>
            </label>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Cache Hit Ratio</h3>
            <p className="mt-2 text-3xl font-bold text-blue-600">
              {(metrics.cache_hit_ratio * 100).toFixed(1)}%
            </p>
            <p className="mt-2 text-sm text-gray-600">
              Hits: {metrics.cache_hits} | Misses: {metrics.cache_misses}
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Active Locks</h3>
            <p className="mt-2 text-3xl font-bold text-purple-600">
              {metrics.active_locks}
            </p>
            <p className="mt-2 text-sm text-gray-600">
              {showAllUsers && user?.is_admin ? 'All locked files' : 'Your locked files'}
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Total Files</h3>
            <p className="mt-2 text-3xl font-bold text-green-600">
              {metrics.total_files}
            </p>
            <p className="mt-2 text-sm text-gray-600">
              {showAllUsers && user?.is_admin ? 'All files in storage' : 'Your files in storage'}
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Storage Used</h3>
            <p className="mt-2 text-3xl font-bold text-orange-600">
              {formatBytes(metrics.total_storage_bytes)}
            </p>
            <p className="mt-2 text-sm text-gray-600">
              {showAllUsers && user?.is_admin ? 'Total system storage' : 'Your storage usage'}
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Upload Throughput</h3>
            <p className="mt-2 text-3xl font-bold text-red-600">
              {metrics.upload_throughput_mbps.toFixed(2)} MB/s
            </p>
            <p className="mt-2 text-sm text-gray-600">
              Average upload speed
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">System Status</h3>
            <p className="mt-2 text-3xl font-bold text-green-600">
              Healthy
            </p>
            <p className="mt-2 text-sm text-gray-600">
              All systems operational
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
