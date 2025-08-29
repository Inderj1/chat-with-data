import { useState } from 'react'
import { LogIn, LogOut, User } from 'lucide-react'

interface AuthButtonProps {
  isAuthenticated: boolean
  userName?: string
  onLogin: () => void
  onLogout: () => void
}

export function AuthButton({ isAuthenticated, userName, onLogin, onLogout }: AuthButtonProps) {
  const [showDropdown, setShowDropdown] = useState(false)

  if (!isAuthenticated) {
    return (
      <button
        onClick={onLogin}
        className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
      >
        <LogIn className="w-4 h-4" />
        <span>Login</span>
      </button>
    )
  }

  return (
    <div className="relative">
      <button
        onClick={() => setShowDropdown(!showDropdown)}
        className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
      >
        <User className="w-4 h-4" />
        <span className="max-w-[150px] truncate">{userName || 'User'}</span>
      </button>
      
      {showDropdown && (
        <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-200 z-50">
          <div className="p-2">
            <div className="px-3 py-2 text-sm text-gray-600 border-b border-gray-100">
              {userName || 'Logged In'}
            </div>
            <button
              onClick={() => {
                setShowDropdown(false)
                onLogout()
              }}
              className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded transition-colors mt-2"
            >
              <LogOut className="w-4 h-4" />
              <span>Logout</span>
            </button>
          </div>
        </div>
      )}
    </div>
  )
}