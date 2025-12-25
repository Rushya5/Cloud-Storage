import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import Navbar from '../components/Navbar'
import * as activityApi from '../api/activity'
import toast from 'react-hot-toast'

export default function ActivityPage() {
  const { user } = useAuth()
  const [activities, setActivities] = useState([])
  const [loading, setLoading] = useState(true)
  const [limit, setLimit] = useState(50)

  useEffect(() => {
    loadActivities()
  }, [limit])

  const loadActivities = async () => {
    setLoading(true)
    try {
      const data = await activityApi.getMyActivities(limit)
      setActivities(data || [])
    } catch (error) {
      console.error('Failed to load activities:', error)
      toast.error(error.response?.data?.detail || 'Failed to load activities')
      setActivities([])
    } finally {
      setLoading(false)
    }
  }

  const formatAction = (action) => {
    if (!action) return 'Unknown'
    return action.charAt(0).toUpperCase() + action.slice(1).replace(/_/g, ' ')
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Activity Feed</h1>
          <p className="mt-2 text-sm text-gray-600">Your recent actions and file activities</p>
        </div>

        <div className="mb-4">
          <label className="text-sm text-gray-600">
            Show last{' '}
            <select
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
              className="border border-gray-300 rounded px-2 py-1"
            >
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
              <option value={200}>200</option>
            </select>
            {' '}activities
          </label>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading activities...</p>
          </div>
        ) : (
          <div className="bg-white shadow rounded-lg overflow-hidden">
            {activities.length === 0 ? (
              <div className="p-8 text-center text-gray-500">
                No activities found
              </div>
            ) : (
              <ul className="divide-y divide-gray-200">
                {activities.map((activity) => (
                  <li key={activity.id} className="p-4 hover:bg-gray-50">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-gray-900">
                            {formatAction(activity.action)}
                          </span>
                          <span className="text-sm text-gray-500">
                            {activity.resource_type}
                          </span>
                        </div>
                        {activity.details && (
                          <p className="mt-1 text-sm text-gray-600">{activity.details}</p>
                        )}
                        <p className="mt-1 text-xs text-gray-400">
                          {activity.created_at || activity.timestamp 
                            ? new Date(activity.created_at || activity.timestamp).toLocaleString()
                            : 'Unknown time'}
                        </p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

