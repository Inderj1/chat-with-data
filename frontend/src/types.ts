export interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  sql?: string
  data?: any[]
  isError?: boolean
}

export interface Conversation {
  id: string
  last_message: string
  timestamp: string
}

export interface QueryResult {
  success: boolean
  data: any[]
  row_count?: number
  error?: string
}

export interface LogEntry {
  timestamp: string
  message: string
  level: string
  host: string
  source: string
  _id: string
  _index: string
}

export interface Table {
  name: string
  dataset: string
  row_count: number
  created: string
  modified: string
  schema: Column[]
}

export interface Column {
  name: string
  type: string
  mode: string
  description?: string
}