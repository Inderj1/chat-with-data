# Claude Chat App

A professional chat interface inspired by Claude.ai with advanced data querying capabilities, NLP-to-SQL conversion, and real-time communication.

## Features

- **Claude-style UI**: Modern, dark-themed interface similar to Anthropic's Claude
- **Clerk Authentication**: Secure user authentication and management
- **NLP to SQL**: Natural language to SQL query generation using AI
- **Multi-Data Source Integration**:
  - BigQuery for structured data
  - Elasticsearch/ELK stack for logs
  - Redis for conversation history
- **Real-time Communication**: WebSocket support for instant messaging
- **Vector Search**: Weaviate integration for semantic table selection
- **Data Visualization**: Interactive data viewer with export capabilities

## Architecture

```
claude-chat-app/
├── frontend/          # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/   # UI components
│   │   ├── hooks/        # Custom React hooks
│   │   ├── lib/          # API client
│   │   └── types/        # TypeScript types
│   └── ...
├── backend/           # Python + FastAPI
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── core/         # Core configurations
│   │   ├── services/     # Business logic
│   │   └── websocket/    # WebSocket handlers
│   └── ...
└── README.md
```

## Prerequisites

- Node.js 18+
- Python 3.9+
- Redis
- Docker (optional, for Weaviate and Elasticsearch)
- Clerk account
- Google Cloud account (for BigQuery)
- Anthropic API key
- OpenAI API key

## Setup

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Start Redis:
```bash
redis-server
```

6. Run the backend:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your Clerk publishable key
```

4. Run the development server:
```bash
npm run dev
```

## Environment Variables

### Backend (.env)
- `CLERK_SECRET_KEY`: Clerk secret key for authentication
- `ANTHROPIC_API_KEY`: For Claude AI integration
- `OPENAI_API_KEY`: For embeddings generation
- `REDIS_HOST`: Redis server host
- `ELASTICSEARCH_HOST`: ELK stack host
- `GOOGLE_CLOUD_PROJECT`: GCP project ID
- `WEAVIATE_URL`: Vector database URL

### Frontend (.env)
- `VITE_CLERK_PUBLISHABLE_KEY`: Clerk publishable key
- `VITE_API_URL`: Backend API URL
- `VITE_WS_URL`: WebSocket URL

## Usage

1. Sign up/Sign in using Clerk authentication
2. Start a new conversation or select an existing one
3. Ask questions about your data in natural language
4. View SQL queries generated from your questions
5. Explore results in the data viewer
6. Export data as CSV

## API Endpoints

### Chat
- `POST /api/v1/chat/message` - Send a message
- `GET /api/v1/chat/conversations` - Get user conversations
- `GET /api/v1/chat/conversation/{id}/messages` - Get conversation messages

### Data
- `POST /api/v1/data/query/sql` - Execute SQL query
- `POST /api/v1/data/query/logs` - Search logs
- `GET /api/v1/data/tables` - List available tables
- `GET /api/v1/data/indices` - List Elasticsearch indices

### WebSocket
- `WS /ws/{conversation_id}` - Real-time messaging

## Development

### Running Tests
```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

### Building for Production

#### Backend
```bash
cd backend
# Use gunicorn or similar for production
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

#### Frontend
```bash
cd frontend
npm run build
# Serve dist folder with any static file server
```

## Docker Support

```yaml
# docker-compose.yml example
version: '3.8'
services:
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
  
  weaviate:
    image: semitechnologies/weaviate:latest
    ports:
      - "8080:8080"
  
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
    environment:
      - discovery.type=single-node
    ports:
      - "9200:9200"
```

## Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

MIT