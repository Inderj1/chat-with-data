import { Plus, MessageSquare, Clock, Settings, ChevronLeft, Menu } from 'lucide-react'
import type { Conversation } from '../types'

interface ConversationSidebarProps {
  conversations: Conversation[]
  currentConversation: string | null
  onSelectConversation: (id: string) => void
  onNewConversation: () => void
  onToggleSidebar?: () => void
}

export function ConversationSidebar({
  conversations,
  currentConversation,
  onSelectConversation,
  onNewConversation,
  onToggleSidebar
}: ConversationSidebarProps) {
  return (
    <div className="w-72 bg-white border-r border-gray-200 flex flex-col h-screen">
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between mb-1">
          <div className="flex items-center space-x-2">
            <div className="h-8 w-8 bg-gray-900 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">CC</span>
            </div>
            <div>
              <h1 className="text-lg font-semibold text-slate-900">Claude Chat</h1>
              <p className="text-xs text-slate-500">AI-powered data assistant</p>
            </div>
          </div>
          <button
            onClick={onToggleSidebar}
            className="p-1.5 hover:bg-gray-100 rounded-lg transition-colors"
            aria-label="Collapse sidebar"
          >
            <ChevronLeft className="h-5 w-5 text-gray-600" />
          </button>
        </div>
      </div>
      
      <div className="p-3 border-b border-gray-200">
        <button
          onClick={onNewConversation}
          className="w-full px-4 py-2 bg-gray-100 text-gray-900 rounded-lg hover:bg-gray-200 flex items-center justify-center gap-2 border border-gray-300 transition-all font-medium text-sm"
        >
          <Plus className="h-4 w-4" />
          <span>New Conversation</span>
        </button>
      </div>
      
      <div className="flex-1 overflow-y-auto p-3">
        <div className="space-y-2">
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => onSelectConversation(conv.id)}
              className={`w-full px-3 py-3 rounded-lg text-left transition-all ${
                currentConversation === conv.id
                  ? 'bg-white shadow-sm border border-gray-200'
                  : 'hover:bg-white hover:shadow-sm'
              }`}
            >
              <div className="flex items-start gap-3">
                <div className={`p-1.5 rounded-lg ${
                  currentConversation === conv.id
                    ? 'bg-gray-100 text-gray-700'
                    : 'bg-white text-gray-500'
                }`}>
                  <MessageSquare className="h-4 w-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate leading-tight">
                    {conv.last_message}
                  </p>
                  <div className="flex items-center gap-1 text-xs text-gray-500 mt-1">
                    <Clock className="h-3 w-3" />
                    <span>{new Date(conv.timestamp).toLocaleDateString()}</span>
                  </div>
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>
      
      {/* Settings button at the bottom */}
      <div className="border-t border-gray-200 p-3">
        <button
          className="w-full px-3 py-2.5 flex items-center gap-3 rounded-lg hover:bg-gray-50 transition-colors text-gray-700"
        >
          <Settings className="h-5 w-5" />
          <span className="font-medium">Settings</span>
        </button>
      </div>
    </div>
  )
}