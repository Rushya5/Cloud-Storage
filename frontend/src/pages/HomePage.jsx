import { Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import Navbar from '../components/Navbar'

export default function HomePage() {
  const { user } = useAuth()

  // If user is logged in, show a welcome message with quick access
  if (user) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
          <div className="text-center mb-12">
            <h1 className="text-5xl font-bold text-gray-900 mb-4">
              Welcome back, {user.email?.split('@')[0]}! 👋
            </h1>
            <p className="text-xl text-gray-600 mb-8">
              Your secure cloud storage is ready
            </p>
            <div className="flex justify-center gap-4">
              <Link
                to="/dashboard"
                className="bg-blue-600 text-white px-8 py-3 rounded-lg text-lg font-semibold hover:bg-blue-700 transition duration-200 shadow-lg hover:shadow-xl"
              >
                Go to Dashboard
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-12">
            <Link
              to="/dashboard"
              className="bg-white rounded-xl shadow-md p-6 hover:shadow-xl transition duration-200 border border-gray-100"
            >
              <div className="text-4xl mb-4">📁</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">My Files</h3>
              <p className="text-gray-600">Access and manage all your files</p>
            </Link>
            <Link
              to="/favorites"
              className="bg-white rounded-xl shadow-md p-6 hover:shadow-xl transition duration-200 border border-gray-100"
            >
              <div className="text-4xl mb-4">⭐</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Favorites</h3>
              <p className="text-gray-600">Quick access to your favorite files</p>
            </Link>
            <Link
              to="/activity"
              className="bg-white rounded-xl shadow-md p-6 hover:shadow-xl transition duration-200 border border-gray-100"
            >
              <div className="text-4xl mb-4">📊</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Activity</h3>
              <p className="text-gray-600">View your recent activity</p>
            </Link>
          </div>
        </div>
      </div>
    )
  }

  // Public landing page for non-authenticated users
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50">
      {/* Navigation Bar */}
      <nav className="bg-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between h-16">
            <div className="flex items-center">
              <Link to="/" className="text-xl font-bold text-blue-600">
                Enhanced Cloud Storage
              </Link>
            </div>
            <div className="flex items-center space-x-4">
              <Link
                to="/login"
                className="text-gray-700 hover:text-blue-600 px-4 py-2 rounded-md text-sm font-medium transition duration-200"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                className="bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 transition duration-200"
              >
                Get Started
              </Link>
            </div>
          </div>
        </div>
      </nav>
      {/* Hero Section */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16">
        <div className="text-center">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6">
            Enhanced Cloud Storage
          </h1>
          <p className="text-xl md:text-2xl text-gray-600 mb-8 max-w-3xl mx-auto">
            Secure, fast, and feature-rich cloud storage solution with advanced file management, 
            real-time collaboration, and enterprise-grade security.
          </p>
          <div className="flex justify-center gap-4 flex-wrap">
            <Link
              to="/signup"
              className="bg-blue-600 text-white px-8 py-4 rounded-lg text-lg font-semibold hover:bg-blue-700 transition duration-200 shadow-lg hover:shadow-xl"
            >
              Get Started Free
            </Link>
            <Link
              to="/login"
              className="bg-white text-blue-600 px-8 py-4 rounded-lg text-lg font-semibold border-2 border-blue-600 hover:bg-blue-50 transition duration-200 shadow-lg hover:shadow-xl"
            >
              Sign In
            </Link>
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="bg-white py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold text-gray-900 mb-4">
              Powerful Features
            </h2>
            <p className="text-xl text-gray-600">
              Everything you need for secure file storage and collaboration
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {/* Feature 1 */}
            <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-xl p-6 border border-blue-200">
              <div className="text-4xl mb-4">🔒</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Secure File Locking</h3>
              <p className="text-gray-700">
                Exclusive file locking with password protection and custom duration. Prevent conflicts and ensure data integrity.
              </p>
            </div>

            {/* Feature 2 */}
            <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-xl p-6 border border-green-200">
              <div className="text-4xl mb-4">📚</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">File Versioning</h3>
              <p className="text-gray-700">
                Track version history and restore previous versions. Never lose your work with automatic version management.
              </p>
            </div>

            {/* Feature 3 */}
            <div className="bg-gradient-to-br from-purple-50 to-purple-100 rounded-xl p-6 border border-purple-200">
              <div className="text-4xl mb-4">👥</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">File Sharing</h3>
              <p className="text-gray-700">
                Share files with specific users or public links. Control permissions with read, write, and delete access.
              </p>
            </div>

            {/* Feature 4 */}
            <div className="bg-gradient-to-br from-yellow-50 to-yellow-100 rounded-xl p-6 border border-yellow-200">
              <div className="text-4xl mb-4">📁</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Folder Organization</h3>
              <p className="text-gray-700">
                Organize files in folders with folder-level locking. Keep your files structured and secure.
              </p>
            </div>

            {/* Feature 5 */}
            <div className="bg-gradient-to-br from-red-50 to-red-100 rounded-xl p-6 border border-red-200">
              <div className="text-4xl mb-4">⚡</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Real-time Updates</h3>
              <p className="text-gray-700">
                WebSocket notifications for lock events, upload progress, and collaboration. Stay in sync with your team.
              </p>
            </div>

            {/* Feature 6 */}
            <div className="bg-gradient-to-br from-indigo-50 to-indigo-100 rounded-xl p-6 border border-indigo-200">
              <div className="text-4xl mb-4">🏷️</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Tags & Comments</h3>
              <p className="text-gray-700">
                Organize files with custom tags and add comments with @mentions. Collaborate effectively on your documents.
              </p>
            </div>

            {/* Feature 7 */}
            <div className="bg-gradient-to-br from-pink-50 to-pink-100 rounded-xl p-6 border border-pink-200">
              <div className="text-4xl mb-4">📄</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Office Document Preview</h3>
              <p className="text-gray-700">
                View Word, Excel, and PowerPoint files directly in your browser. No need to download to preview.
              </p>
            </div>

            {/* Feature 8 */}
            <div className="bg-gradient-to-br from-teal-50 to-teal-100 rounded-xl p-6 border border-teal-200">
              <div className="text-4xl mb-4">🔍</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Duplicate Detection</h3>
              <p className="text-gray-700">
                Automatically detect and remove duplicate files. Save storage space and keep your files organized.
              </p>
            </div>

            {/* Feature 9 */}
            <div className="bg-gradient-to-br from-orange-50 to-orange-100 rounded-xl p-6 border border-orange-200">
              <div className="text-4xl mb-4">☁️</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">AWS S3 Integration</h3>
              <p className="text-gray-700">
                Scalable cloud storage with AWS S3 or MinIO. Store files securely in the cloud with high availability.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* How It Works Section */}
      <div className="bg-gray-50 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold text-gray-900 mb-4">
              How It Works
            </h2>
            <p className="text-xl text-gray-600">
              Simple, secure, and efficient file management
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="text-center">
              <div className="bg-blue-600 text-white rounded-full w-16 h-16 flex items-center justify-center text-2xl font-bold mx-auto mb-4">
                1
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Sign Up</h3>
              <p className="text-gray-600">
                Create your free account in seconds. No credit card required.
              </p>
            </div>

            <div className="text-center">
              <div className="bg-green-600 text-white rounded-full w-16 h-16 flex items-center justify-center text-2xl font-bold mx-auto mb-4">
                2
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Upload Files</h3>
              <p className="text-gray-600">
                Drag and drop or browse to upload your files. Supports all file types.
              </p>
            </div>

            <div className="text-center">
              <div className="bg-purple-600 text-white rounded-full w-16 h-16 flex items-center justify-center text-2xl font-bold mx-auto mb-4">
                3
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">Manage & Share</h3>
              <p className="text-gray-600">
                Organize, lock, version, and share your files with team members.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Security Section */}
      <div className="bg-white py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-4xl font-bold text-gray-900 mb-4">
              Enterprise-Grade Security
            </h2>
            <p className="text-xl text-gray-600">
              Your files are protected with industry-standard security measures
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="text-center p-6">
              <div className="text-3xl mb-3">🔐</div>
              <h4 className="font-semibold text-gray-900 mb-2">JWT Authentication</h4>
              <p className="text-sm text-gray-600">Secure token-based authentication</p>
            </div>
            <div className="text-center p-6">
              <div className="text-3xl mb-3">🛡️</div>
              <h4 className="font-semibold text-gray-900 mb-2">2FA Support</h4>
              <p className="text-sm text-gray-600">Two-factor authentication for admins</p>
            </div>
            <div className="text-center p-6">
              <div className="text-3xl mb-3">🔑</div>
              <h4 className="font-semibold text-gray-900 mb-2">Write Passkeys</h4>
              <p className="text-sm text-gray-600">Admin-managed passkeys for write operations</p>
            </div>
            <div className="text-center p-6">
              <div className="text-3xl mb-3">🦠</div>
              <h4 className="font-semibold text-gray-900 mb-2">Antivirus Scanning</h4>
              <p className="text-sm text-gray-600">Optional ClamAV integration</p>
            </div>
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 py-16">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-4xl font-bold text-white mb-4">
            Ready to Get Started?
          </h2>
          <p className="text-xl text-blue-100 mb-8">
            Join thousands of users who trust Enhanced Cloud Storage for their file management needs.
          </p>
          <div className="flex justify-center gap-4 flex-wrap">
            <Link
              to="/signup"
              className="bg-white text-blue-600 px-8 py-4 rounded-lg text-lg font-semibold hover:bg-gray-100 transition duration-200 shadow-lg hover:shadow-xl"
            >
              Create Free Account
            </Link>
            <Link
              to="/login"
              className="bg-transparent text-white px-8 py-4 rounded-lg text-lg font-semibold border-2 border-white hover:bg-white hover:text-blue-600 transition duration-200"
            >
              Sign In
            </Link>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-300 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div>
              <h3 className="text-white text-lg font-semibold mb-4">Enhanced Cloud Storage</h3>
              <p className="text-sm">
                Secure, fast, and feature-rich cloud storage solution for individuals and teams.
              </p>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-4">Features</h4>
              <ul className="space-y-2 text-sm">
                <li>File Locking & Versioning</li>
                <li>File Sharing & Collaboration</li>
                <li>Office Document Preview</li>
                <li>Duplicate Detection</li>
              </ul>
            </div>
            <div>
              <h4 className="text-white font-semibold mb-4">Security</h4>
              <ul className="space-y-2 text-sm">
                <li>JWT Authentication</li>
                <li>2FA Support</li>
                <li>Write Passkeys</li>
                <li>Antivirus Scanning</li>
              </ul>
            </div>
          </div>
          <div className="border-t border-gray-800 mt-8 pt-8 text-center text-sm">
            <p>© 2024 Enhanced Cloud Storage. Built with FastAPI and React.</p>
          </div>
        </div>
      </footer>
    </div>
  )
}

