import { useAuth as useClerkAuth } from '@clerk/clerk-react'

export function useOptionalAuth() {
  try {
    // Try to use Clerk auth if available
    const auth = useClerkAuth()
    return {
      getToken: auth.getToken,
      isAuthenticated: true
    }
  } catch (error) {
    // Return mock auth for development
    return {
      getToken: async () => null,
      isAuthenticated: false
    }
  }
}