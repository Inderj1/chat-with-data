import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ChatInterface } from './components/ChatInterface'
import { ThemeProvider } from './components/ThemeProvider'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
    },
  },
})

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <div className="min-h-screen bg-white">
          <div className="flex h-screen">
            <ChatInterface />
          </div>
        </div>
      </ThemeProvider>
    </QueryClientProvider>
  )
}

export default App