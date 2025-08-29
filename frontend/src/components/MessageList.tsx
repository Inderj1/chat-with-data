import { motion } from 'framer-motion'
import { User, Bot, AlertTriangle, Code } from 'lucide-react'
import type { Message } from '../types'
import ReactMarkdown from 'react-markdown'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'

interface MessageListProps {
  messages: Message[]
}

export function MessageList({ messages }: MessageListProps) {
  return (
    <div className="flex flex-col gap-4 p-6 max-w-6xl mx-auto">
      {messages.length === 0 && (
        <div className="text-center py-16">
          <div className="inline-flex items-center justify-center h-16 w-16 bg-gradient-to-br from-blue-50 to-blue-100 rounded-2xl mb-4">
            <Bot className="h-8 w-8 text-blue-600" />
          </div>
          <h3 className="text-xl font-semibold text-slate-900 mb-2">Start a conversation</h3>
          <p className="text-sm text-slate-600 max-w-md mx-auto">
            I can help you analyze data, write SQL queries, search logs, and answer questions about your database.
          </p>
        </div>
      )}
      
      {messages.map((message, index) => (
        <motion.div
          key={index}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'} mb-2`}
        >
          <div className={`flex gap-3 max-w-[80%] ${message.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
            <div className="flex-shrink-0">
              <div className={`h-8 w-8 rounded-full flex items-center justify-center shadow-sm ${
                message.role === 'user' 
                  ? 'bg-gradient-to-br from-blue-500 to-blue-600 text-white' 
                  : message.isError 
                    ? 'bg-red-50 text-red-600 border border-red-200'
                    : 'bg-white text-slate-700 border border-slate-200'
              }`}>
                {message.role === 'user' ? (
                  <User className="h-4 w-4" />
                ) : message.isError ? (
                  <AlertTriangle className="h-4 w-4" />
                ) : (
                  <Bot className="h-4 w-4" />
                )}
              </div>
            </div>
            
            <div className={`flex flex-col ${message.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`px-4 py-2.5 rounded-2xl ${
                message.role === 'user'
                  ? 'bg-blue-500 text-white shadow-sm rounded-br-sm'
                  : message.isError
                    ? 'bg-red-50 text-red-900 border border-red-200 rounded-bl-sm'
                    : 'bg-white text-slate-800 shadow-sm border border-slate-200 rounded-bl-sm'
              }`}>
              {message.role === 'assistant' ? (
                <div className="text-sm leading-relaxed">
                  {(() => {
                    const content = typeof message.content === 'string' ? message.content : JSON.stringify(message.content, null, 2);
                    return (
                      <ReactMarkdown
                        components={{
                          p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                          ul: ({ children }) => <ul className="list-disc pl-4 mb-2">{children}</ul>,
                          ol: ({ children }) => <ol className="list-decimal pl-4 mb-2">{children}</ol>,
                          li: ({ children }) => <li className="mb-1">{children}</li>,
                          h1: ({ children }) => <h1 className="text-lg font-semibold mb-2">{children}</h1>,
                          h2: ({ children }) => <h2 className="text-base font-semibold mb-2">{children}</h2>,
                          h3: ({ children }) => <h3 className="text-sm font-semibold mb-1">{children}</h3>,
                          code({ inline, className, children, ...props }) {
                            const match = /language-(\w+)/.exec(className || '')
                            return !inline && match ? (
                              <div className="my-2 overflow-x-auto">
                                <SyntaxHighlighter
                                  style={oneDark}
                                  language={match[1]}
                                  PreTag="div"
                                  customStyle={{
                                    margin: 0,
                                    borderRadius: '0.375rem',
                                    fontSize: '0.875rem',
                                  }}
                                  {...props}
                                >
                                  {String(children).replace(/\n$/, '')}
                                </SyntaxHighlighter>
                              </div>
                            ) : (
                              <code className="bg-slate-100 px-1 py-0.5 rounded text-xs" {...props}>
                                {children}
                              </code>
                            )
                          },
                          pre: ({ children }) => <>{children}</>,
                          blockquote: ({ children }) => (
                            <blockquote className="border-l-2 border-slate-300 pl-3 italic my-2">
                              {children}
                            </blockquote>
                          ),
                        }}
                      >
                        {content}
                      </ReactMarkdown>
                    );
                  })()
                  }
                </div>
              ) : (
                <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                  {typeof message.content === 'string' ? message.content : JSON.stringify(message.content)}
                </p>
              )}
              
              {message.sql && (
                <div className="mt-2 p-2 bg-slate-100 rounded-md overflow-x-auto">
                  <div className="flex items-center gap-2 text-xs text-slate-600 mb-1">
                    <Code className="h-3 w-3" />
                    <span className="font-medium">SQL Query</span>
                  </div>
                  <SyntaxHighlighter
                    style={oneDark}
                    language="sql"
                    PreTag="div"
                    customStyle={{ 
                      fontSize: '0.75rem', 
                      margin: 0,
                      borderRadius: '0.25rem',
                    }}
                  >
                    {message.sql}
                  </SyntaxHighlighter>
                </div>
              )}
            </div>
              <div className="flex items-center gap-2 mt-1 px-1">
                <span className="text-xs text-slate-400">
                  {new Date(message.timestamp).toLocaleTimeString('en-US', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </span>
              </div>
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  )
}