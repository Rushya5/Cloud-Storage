import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import * as authApi from '../api/auth'
import toast from 'react-hot-toast'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [loading, setLoading] = useState(false)
  const [requires2FA, setRequires2FA] = useState(false)
  const { login, setAuth } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    
    try {
      if (requires2FA) {
        const response = await authApi.loginWith2FA(email, password, code)
        if (response && response.access_token && response.user) {
          setAuth(response.access_token, response.user)
          toast.success('Logged in successfully')
          navigate('/dashboard')
        } else {
          console.error('Invalid 2FA response:', response)
          toast.error('Invalid response from server')
        }
      } else {
        const response = await authApi.login(email, password)
        console.log('Login response:', response)
        
        if (response.requires_2fa) {
          setRequires2FA(true)
          toast.info('Two-factor authentication required')
        } else if (response && response.access_token && response.user) {
          setAuth(response.access_token, response.user)
          toast.success('Logged in successfully')
          navigate('/dashboard')
        } else {
          console.error('Invalid login response:', response)
          toast.error('Invalid response from server. Please check console for details.')
        }
      }
    } catch (error) {
      console.error('Login error:', error)
      console.error('Error response:', error.response)
      const errorMessage = error.response?.data?.detail || error.message || 'Login failed'
      toast.error(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-500 to-purple-600">
      <div className="bg-white p-8 rounded-lg shadow-2xl w-full max-w-md">
        <h1 className="text-3xl font-bold text-center text-gray-800 mb-6">
          Enhanced Cloud Storage
        </h1>
        <h2 className="text-xl font-semibold text-center text-gray-600 mb-8">
          Login
        </h2>
        
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="Enter your email"
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="Enter your password"
            />
          </div>

          {requires2FA && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                2FA Code
              </label>
              <input
                type="text"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                placeholder="Enter 6-digit code"
                maxLength={6}
              />
            </div>
          )}
          
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 disabled:bg-gray-400 transition duration-200"
          >
            {loading ? 'Logging in...' : requires2FA ? 'Verify & Login' : 'Login'}
          </button>
        </form>
        
        <p className="mt-4 text-center text-sm text-gray-600">
          Don't have an account?{' '}
          <Link to="/signup" className="text-blue-600 hover:text-blue-800 font-semibold">
            Sign up
          </Link>
        </p>

        <p className="mt-2 text-center text-sm text-gray-600">
          <Link to="/forgot-password" className="text-blue-600 hover:text-blue-800">
            Forgot password?
          </Link>
        </p>

        <p className="mt-4 text-center text-sm text-gray-600">
          <Link to="/" className="text-gray-500 hover:text-gray-700">
            ← Back to Home
          </Link>
        </p>
      </div>
    </div>
  )
}
