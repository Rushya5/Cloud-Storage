import { useState, useEffect } from 'react'
import { useAuth } from '../contexts/AuthContext'
import Navbar from '../components/Navbar'
import * as usersApi from '../api/users'
import toast from 'react-hot-toast'

export default function UserManagementPage() {
  const { user } = useAuth()
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [passkeys, setPasskeys] = useState({}) // { userId: passkey }
  const [showPasskey, setShowPasskey] = useState({}) // { userId: true/false }
  const [generating, setGenerating] = useState({}) // { userId: true/false }

  useEffect(() => {
    if (user?.is_admin) {
      loadUsers()
    }
  }, [user])

  const loadUsers = async () => {
    try {
      setLoading(true)
      const data = await usersApi.listUsers()
      // Filter out admin users - only show regular users for passkey management
      const regularUsers = data.filter(u => !u.is_admin)
      setUsers(regularUsers)
      // Load passkeys for regular users only
      const passkeyMap = {}
      for (const u of regularUsers) {
        try {
          const passkeyData = await usersApi.getUserPasskey(u.id)
          if (passkeyData.has_passkey) {
            passkeyMap[u.id] = passkeyData.passkey
          }
        } catch (error) {
          console.error(`Failed to load passkey for user ${u.id}:`, error)
        }
      }
      setPasskeys(passkeyMap)
    } catch (error) {
      toast.error('Failed to load users')
      console.error('Error loading users:', error)
    } finally {
      setLoading(false)
    }
  }

  const generatePasskey = async (userId, userEmail) => {
    try {
      setGenerating(prev => ({ ...prev, [userId]: true }))
      const response = await usersApi.setUserPasskey(userId, null) // null generates a new one
      setPasskeys(prev => ({ ...prev, [userId]: response.passkey }))
      setShowPasskey(prev => ({ ...prev, [userId]: true }))
      toast.success(`Passkey generated for ${userEmail}`)
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to generate passkey')
    } finally {
      setGenerating(prev => ({ ...prev, [userId]: false }))
    }
  }

  const setCustomPasskey = async (userId, userEmail, customPasskey) => {
    if (!customPasskey || customPasskey.trim().length < 4) {
      toast.error('Passkey must be at least 4 characters')
      return
    }
    
    try {
      setGenerating(prev => ({ ...prev, [userId]: true }))
      const response = await usersApi.setUserPasskey(userId, customPasskey.trim())
      setPasskeys(prev => ({ ...prev, [userId]: response.passkey }))
      setShowPasskey(prev => ({ ...prev, [userId]: true }))
      toast.success(`Passkey set for ${userEmail}`)
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to set passkey')
    } finally {
      setGenerating(prev => ({ ...prev, [userId]: false }))
    }
  }

  const clearPasskey = async (userId, userEmail) => {
    if (!confirm(`Are you sure you want to clear the passkey for ${userEmail}?`)) {
      return
    }
    
    try {
      setGenerating(prev => ({ ...prev, [userId]: true }))
      await usersApi.setUserPasskey(userId, '') // Empty string to clear
      setPasskeys(prev => {
        const newPasskeys = { ...prev }
        delete newPasskeys[userId]
        return newPasskeys
      })
      setShowPasskey(prev => ({ ...prev, [userId]: false }))
      toast.success(`Passkey cleared for ${userEmail}`)
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to clear passkey')
    } finally {
      setGenerating(prev => ({ ...prev, [userId]: false }))
    }
  }

  const toggleShowPasskey = (userId) => {
    setShowPasskey(prev => ({ ...prev, [userId]: !prev[userId] }))
  }

  if (!user?.is_admin) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="bg-white shadow rounded-lg p-6">
            <h1 className="text-2xl font-bold text-gray-900">Access Denied</h1>
            <p className="mt-2 text-gray-600">You must be an admin to access this page.</p>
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
          <h1 className="text-3xl font-bold text-gray-900">User Management</h1>
          <p className="mt-2 text-sm text-gray-600">
            Manage users and their write passkeys. Passkeys are required for users to perform write operations (upload, delete, create new version).
          </p>
        </div>

        {loading ? (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
            <p className="mt-4 text-gray-600">Loading users...</p>
          </div>
        ) : (
          <div className="bg-white shadow rounded-lg overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Email
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Role
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Passkey Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {users.map((u) => (
                  <UserRow
                    key={u.id}
                    user={u}
                    passkey={passkeys[u.id]}
                    showPasskey={showPasskey[u.id]}
                    generating={generating[u.id]}
                    onGenerate={() => generatePasskey(u.id, u.email)}
                    onSetCustom={(customPasskey) => setCustomPasskey(u.id, u.email, customPasskey)}
                    onClear={() => clearPasskey(u.id, u.email)}
                    onToggleShow={() => toggleShowPasskey(u.id)}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

function UserRow({ user, passkey, showPasskey, generating, onGenerate, onSetCustom, onClear, onToggleShow }) {
  const [showSetCustom, setShowSetCustom] = useState(false)
  const [customPasskey, setCustomPasskey] = useState('')

  const hasPasskey = !!passkey

  return (
    <tr>
      <td className="px-6 py-4 whitespace-nowrap">
        <div className="text-sm font-medium text-gray-900">{user.email}</div>
      </td>
      <td className="px-6 py-4 whitespace-nowrap">
        {user.is_admin ? (
          <span className="px-2 py-1 text-xs font-medium bg-purple-100 text-purple-800 rounded">
            Admin
          </span>
        ) : (
          <span className="px-2 py-1 text-xs font-medium bg-gray-100 text-gray-800 rounded">
            User
          </span>
        )}
      </td>
      <td className="px-6 py-4 whitespace-nowrap">
        {hasPasskey ? (
          <div className="flex items-center gap-2">
            <span className="px-2 py-1 text-xs font-medium bg-green-100 text-green-800 rounded">
              Has Passkey
            </span>
            {showPasskey ? (
              <div className="flex items-center gap-2">
                <code className="px-2 py-1 bg-gray-100 text-gray-900 rounded text-sm font-mono">
                  {passkey}
                </code>
                <button
                  onClick={onToggleShow}
                  className="text-xs text-gray-600 hover:text-gray-900"
                >
                  Hide
                </button>
              </div>
            ) : (
              <button
                onClick={onToggleShow}
                className="text-xs text-blue-600 hover:text-blue-800"
              >
                Show
              </button>
            )}
          </div>
        ) : (
          <span className="px-2 py-1 text-xs font-medium bg-yellow-100 text-yellow-800 rounded">
            No Passkey
          </span>
        )}
      </td>
      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
        <div className="flex items-center gap-2">
          {!hasPasskey ? (
            <>
              <button
                onClick={onGenerate}
                disabled={generating}
                className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-gray-400 text-xs"
              >
                {generating ? 'Generating...' : 'Generate Passkey'}
              </button>
              <button
                onClick={() => setShowSetCustom(true)}
                disabled={generating}
                className="px-3 py-1 bg-gray-600 text-white rounded hover:bg-gray-700 disabled:bg-gray-400 text-xs"
              >
                Set Custom
              </button>
            </>
          ) : (
            <>
              <button
                onClick={onGenerate}
                disabled={generating}
                className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-gray-400 text-xs"
              >
                {generating ? 'Regenerating...' : 'Regenerate'}
              </button>
              <button
                onClick={() => setShowSetCustom(true)}
                disabled={generating}
                className="px-3 py-1 bg-gray-600 text-white rounded hover:bg-gray-700 disabled:bg-gray-400 text-xs"
              >
                Change
              </button>
              <button
                onClick={onClear}
                disabled={generating}
                className="px-3 py-1 bg-red-600 text-white rounded hover:bg-red-700 disabled:bg-gray-400 text-xs"
              >
                Clear
              </button>
            </>
          )}
        </div>
        {showSetCustom && (
          <div className="mt-2 p-3 bg-gray-50 rounded border">
            <input
              type="text"
              value={customPasskey}
              onChange={(e) => setCustomPasskey(e.target.value)}
              placeholder="Enter custom passkey (min 4 chars)"
              className="w-full px-3 py-2 border border-gray-300 rounded text-sm mb-2"
              autoFocus
            />
            <div className="flex gap-2">
              <button
                onClick={() => {
                  onSetCustom(customPasskey)
                  setCustomPasskey('')
                  setShowSetCustom(false)
                }}
                disabled={!customPasskey.trim() || customPasskey.trim().length < 4}
                className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-gray-400 text-xs"
              >
                Set
              </button>
              <button
                onClick={() => {
                  setShowSetCustom(false)
                  setCustomPasskey('')
                }}
                className="px-3 py-1 bg-gray-300 text-gray-700 rounded hover:bg-gray-400 text-xs"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </td>
    </tr>
  )
}

