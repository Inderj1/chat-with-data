import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const api = {
  async sendMessage(data: {
    message: string
    conversation_id?: string
    context?: any
  }, token?: string) {
    const headers: any = {}
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }
    const response = await apiClient.post('/api/v1/chat/message', data, { headers })
    return response.data
  },

  async getConversations(token?: string) {
    const headers: any = {}
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }
    const response = await apiClient.get('/api/v1/chat/conversations', { headers })
    return response.data
  },

  async getConversationMessages(conversationId: string, token?: string) {
    const headers: any = {}
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }
    const response = await apiClient.get(`/api/v1/chat/conversation/${conversationId}/messages`, { headers })
    return response.data
  },

  async executeSQL(query: string, token: string) {
    const response = await apiClient.post('/api/v1/data/query/sql', 
      { query, limit: 1000 },
      { headers: { Authorization: `Bearer ${token}` } }
    )
    return response.data
  },

  async searchLogs(data: {
    query: string
    index?: string
    start_time?: string
    end_time?: string
    size?: number
  }, token: string) {
    const response = await apiClient.post('/api/v1/data/query/logs', data, {
      headers: { Authorization: `Bearer ${token}` }
    })
    return response.data
  },

  async getTables(token: string) {
    const response = await apiClient.get('/api/v1/data/tables', {
      headers: { Authorization: `Bearer ${token}` }
    })
    return response.data
  },

  async getIndices(token: string) {
    const response = await apiClient.get('/api/v1/data/indices', {
      headers: { Authorization: `Bearer ${token}` }
    })
    return response.data
  },
}