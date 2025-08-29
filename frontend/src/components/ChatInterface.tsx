import { useState, useRef, useEffect } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Send, Loader2, Database, AlertCircle, Menu } from 'lucide-react'
import { MessageList } from './MessageList'
import { ConversationSidebar } from './ConversationSidebar'
import { SimpleDataViewer } from './SimpleDataViewer'
import { AuthButton } from './AuthButton'
import { api } from '../lib/api'
import { useWebSocket } from '../hooks/useWebSocket'
import { useOptionalAuth } from '../hooks/useOptionalAuth'
import type { Message, Conversation } from '../types'

export function ChatInterface() {
  const { getToken } = useOptionalAuth()
  const [message, setMessage] = useState('')
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [userName, setUserName] = useState<string | undefined>()
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [showData, setShowData] = useState(false)
  const [currentData, setCurrentData] = useState<any>(null)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const { sendMessage: wsSendMessage, isConnected } = useWebSocket(
    conversationId || undefined,
    (msg) => {
      setMessages(prev => [...prev, msg])
    }
  )

  const { data: conversations, refetch: refetchConversations } = useQuery({
    queryKey: ['conversations'],
    queryFn: async () => {
      const token = await getToken()
      return api.getConversations(token || undefined)
    },
    enabled: true, // Always enabled since auth is optional
  })

  const sendMessageMutation = useMutation({
    mutationFn: async (content: string) => {
      const token = await getToken()
      return api.sendMessage({
        message: content,
        conversation_id: conversationId || undefined,
        context: {
          previous_messages: messages.slice(-5)
        }
      }, token || undefined)
    },
    onSuccess: (data) => {
      if (!conversationId) {
        setConversationId(data.conversation_id)
      }
      
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: data.message,
          timestamp: new Date().toISOString(),
          sql: data.sql,
          data: data.data,
        }
      ])

      if (data.data && Array.isArray(data.data) && data.data.length > 0) {
        setCurrentData(data.data)
        setShowData(true)
      }

      refetchConversations()
    },
    onError: (error) => {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `Error: ${error.message}`,
          timestamp: new Date().toISOString(),
          isError: true
        }
      ])
    }
  })

  const handleSendMessage = () => {
    if (!message.trim() || sendMessageMutation.isPending) return

    const userMessage: Message = {
      role: 'user',
      content: message,
      timestamp: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setMessage('')
    
    sendMessageMutation.mutate(message)
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const loadConversation = async (id: string) => {
    const token = await getToken()
    const response = await api.getConversationMessages(id, token || undefined)
    setMessages(response.messages)
    setConversationId(id)
  }

  const startNewConversation = () => {
    setConversationId(null)
    setMessages([])
    setCurrentData(null)
    setShowData(false)
  }

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="flex w-full h-full">
      {/* Collapsible sidebar with animation */}
      <div className={`transition-all duration-300 ease-in-out ${sidebarOpen ? 'w-72' : 'w-0'} relative flex-shrink-0`}>
        <div className={`${sidebarOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'} transition-opacity duration-300`}>
          <ConversationSidebar
            conversations={conversations || []}
            currentConversation={conversationId}
            onSelectConversation={loadConversation}
            onNewConversation={startNewConversation}
            onToggleSidebar={() => setSidebarOpen(false)}
          />
        </div>
      </div>
      
      <div className="flex-1 flex flex-col bg-white">
        {/* Header bar that starts after sidebar */}
        <header className="bg-white border-b border-slate-200 shadow-sm h-16 flex items-center justify-between px-6">
          <div className="flex items-center">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 hover:bg-gray-50 rounded-lg transition-all mr-4"
                aria-label="Open sidebar"
              >
                <Menu className="h-5 w-5 text-slate-700" />
              </button>
            )}
          </div>
          
          <div className="flex items-center gap-4">
            <div className="text-xs px-2 py-1 bg-slate-100 text-slate-600 rounded-full">Development Mode</div>
            <AuthButton 
              isAuthenticated={isAuthenticated}
              userName={userName}
              onLogin={() => {
                // TODO: Implement actual Clerk login
                setIsAuthenticated(true)
                setUserName("Demo User")
              }}
              onLogout={() => {
                setIsAuthenticated(false)
                setUserName(undefined)
              }}
            />
          </div>
        </header>

        <div className="flex-1 overflow-y-auto bg-gradient-to-b from-slate-50/50 to-white">
          <MessageList messages={messages} />
          <div ref={messagesEndRef} />
        </div>
        
        <div className="bg-white border-t border-slate-200 px-4 py-3">
          <div className="max-w-4xl mx-auto">
            {false && (
              <div className="flex items-center gap-2 text-sm text-amber-600 bg-amber-50 px-3 py-2 rounded-lg mb-3">
                <AlertCircle className="h-4 w-4" />
                <span>Connection lost. Messages will be sent when reconnected.</span>
              </div>
            )}
            
            <div className="flex gap-2">
              <div className="flex-1 relative">
                <textarea
                  ref={inputRef}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Type your message here..."
                  className="w-full px-4 py-2.5 bg-slate-50 text-slate-900 rounded-full resize-none focus:outline-none focus:ring-2 focus:ring-blue-100 focus:bg-white border border-slate-300 transition-all placeholder-slate-400"
                  rows={1}
                  style={{ minHeight: '42px', maxHeight: '120px' }}
                />
              </div>
              
              <button
                onClick={handleSendMessage}
                disabled={!message.trim() || sendMessageMutation.isPending}
                className="px-4 py-2.5 bg-blue-500 text-white rounded-full hover:bg-blue-600 disabled:bg-slate-300 disabled:cursor-not-allowed flex items-center gap-2 shadow-sm transition-all"
              >
                {sendMessageMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
              </button>
              
              {currentData && Array.isArray(currentData) && currentData.length > 0 && (
                <button
                  onClick={() => setShowData(!showData)}
                  className="px-3 py-2.5 bg-slate-100 text-slate-700 rounded-full hover:bg-slate-200 flex items-center gap-2 transition-colors"
                >
                  <Database className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
      
      {showData && currentData && Array.isArray(currentData) && currentData.length > 0 && (
        <SimpleDataViewer
          data={currentData}
          onClose={() => setShowData(false)}
        />
      )}
    </div>
  )
}