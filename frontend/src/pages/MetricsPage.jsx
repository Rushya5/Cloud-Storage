import { useState, useEffect } from 'react'
import { getMetrics } from '../api/metrics'
import toast from 'react-hot-toast'
import Navbar from '../components/Navbar'

export default function MetricsPage() {
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadMetrics = async () => {
    try {
      const data = await getMetrics()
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
  }, [])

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
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Performance Metrics</h1>
          <p className="mt-2 text-sm text-gray-600">
            Real-time performance and usage statistics
          </p>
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
              Currently locked files
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Total Files</h3>
            <p className="mt-2 text-3xl font-bold text-green-600">
              {metrics.total_files}
            </p>
            <p className="mt-2 text-sm text-gray-600">
              Files in storage
            </p>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-sm font-medium text-gray-500">Storage Used</h3>
            <p className="mt-2 text-3xl font-bold text-orange-600">
              {formatBytes(metrics.total_storage_bytes)}
            </p>
            <p className="mt-2 text-sm text-gray-600">
              Total disk usage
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
