import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import Navbar from '../components/Navbar'
import * as authApi from '../api/auth'
import toast from 'react-hot-toast'

export default function TwoFactorSetupPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [status, setStatus] = useState(null)
  const [setupData, setSetupData] = useState(null)
  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadStatus()
  }, [])

  const loadStatus = async () => {
    try {
      const data = await authApi.get2FAStatus()
      setStatus(data)
    } catch (error) {
      toast.error('Failed to load 2FA status')
    }
  }

  const handleSetup = async () => {
    setLoading(true)
    try {
      const data = await authApi.setup2FA()
      setSetupData(data)
      toast.success('2FA setup initiated. Scan the QR code with your authenticator app.')
    } catch (error) {
      toast.error('Failed to setup 2FA')
    } finally {
      setLoading(false)
    }
  }

  const handleEnable = async () => {
    if (!code || code.length !== 6) {
      toast.error('Please enter a valid 6-digit code')
      return
    }
    
    setLoading(true)
    try {
      if (setupData?.secret) {
        await authApi.enable2FAWithSecret(setupData.secret, code)
      } else {
        await authApi.enable2FA(code)
      }
      toast.success('2FA enabled successfully')
      await loadStatus()
      setSetupData(null)
      setCode('')
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to enable 2FA')
    } finally {
      setLoading(false)
    }
  }

  const handleDisable = async () => {
    if (!code || code.length !== 6) {
      toast.error('Please enter a valid 6-digit code')
      return
    }
    
    if (!confirm('Are you sure you want to disable 2FA? This will reduce your account security.')) {
      return
    }
    
    setLoading(true)
    try {
      await authApi.disable2FA(code)
      toast.success('2FA disabled successfully')
      await loadStatus()
      setCode('')
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to disable 2FA')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Two-Factor Authentication</h1>
          <p className="mt-2 text-sm text-gray-600">Secure your account with 2FA</p>
        </div>

        <div className="bg-white shadow rounded-lg p-6">
          {status && (
            <div className="mb-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-lg font-medium text-gray-900">Status</h3>
                  <p className="text-sm text-gray-600">
                    {status.enabled ? (
                      <span className="text-green-600">2FA is enabled</span>
                    ) : (
                      <span className="text-gray-600">2FA is disabled</span>
                    )}
                  </p>
                </div>
              </div>
            </div>
          )}

          {setupData && (
            <div className="mb-6 p-4 bg-blue-50 rounded-lg">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Scan QR Code</h3>
              {setupData.qr_code && (
                <div className="flex justify-center mb-4">
                  <img src={setupData.qr_code} alt="QR Code" className="border-2 border-gray-300" />
                </div>
              )}
              {setupData.secret && (
                <div className="mb-4">
                  <p className="text-sm text-gray-600 mb-2">Or enter this secret manually:</p>
                  <code className="block p-2 bg-white border border-gray-300 rounded text-sm font-mono">
                    {setupData.secret}
                  </code>
                </div>
              )}
              <div className="mt-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Enter 6-digit code from your authenticator app
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={code}
                    onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    className="border border-gray-300 rounded px-3 py-2 flex-1"
                    placeholder="000000"
                    maxLength={6}
                  />
                  <button
                    onClick={handleEnable}
                    disabled={loading || code.length !== 6}
                    className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:bg-gray-400"
                  >
                    Enable 2FA
                  </button>
                </div>
              </div>
            </div>
          )}

          {!setupData && (
            <div className="space-y-4">
              {status?.enabled ? (
                <div>
                  <h3 className="text-lg font-medium text-gray-900 mb-4">Disable 2FA</h3>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={code}
                      onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                      className="border border-gray-300 rounded px-3 py-2 flex-1"
                      placeholder="Enter 6-digit code"
                      maxLength={6}
                    />
                    <button
                      onClick={handleDisable}
                      disabled={loading || code.length !== 6}
                      className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700 disabled:bg-gray-400"
                    >
                      Disable 2FA
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  onClick={handleSetup}
                  disabled={loading}
                  className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:bg-gray-400"
                >
                  {loading ? 'Setting up...' : 'Setup 2FA'}
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

