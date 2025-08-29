from typing import Dict, List, Optional, Any
import anthropic
from app.core.config import settings
from app.services.sql_generator import SQLGenerator
from app.services.bigquery_service import BigQueryService
from app.services.elasticsearch_service import ElasticsearchService
import json
import re

class ChatService:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY) if settings.ANTHROPIC_API_KEY else None
        self.sql_generator = SQLGenerator()
        self.bq_service = BigQueryService()
        self.es_service = ElasticsearchService()
    
    async def process_message(
        self,
        message: str,
        conversation_id: str,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        intent = self._classify_intent(message)
        
        if intent == "sql_query":
            return await self._handle_sql_query(message, context)
        elif intent == "log_search":
            return await self._handle_log_search(message, context)
        elif intent == "general":
            return await self._handle_general_chat(message, context)
        else:
            return {
                "message": "I understand you're asking about data. Could you please be more specific?",
                "metadata": {"intent": intent}
            }
    
    def _classify_intent(self, message: str) -> str:
        message_lower = message.lower()
        
        # Data query keywords - much broader to catch natural language questions
        data_keywords = [
            # Action words
            "show", "list", "get", "find", "display", "what", "which", "how many", "count",
            "calculate", "sum", "total", "average", "group", "filter",
            # Business terms
            "accounting", "document", "financial", "journal", "entry", "entries",
            "order", "orders", "production", "sales", "billing", "invoice",
            "material", "product", "inventory", "stock",
            "customer", "vendor", "supplier", 
            "company code", "plant", "cost center",
            "revenue", "profit", "amount", "balance",
            # Table names (partial matches)
            "acdoca", "bkpf", "bseg", "aufk", "vbak", "mara", "kna1", "lfa1",
            # SQL terms (keep these too)
            "select", "from", "where", "table", "data", "records", "rows"
        ]
        
        log_keywords = ["log", "logs", "error", "warning", "trace", "debug", "elasticsearch", "elk"]
        
        # Check for data queries first (most common)
        if any(keyword in message_lower for keyword in data_keywords):
            return "sql_query"
        elif any(keyword in message_lower for keyword in log_keywords):
            return "log_search"
        else:
            # If it contains question words, likely a data query
            question_words = ["what", "when", "where", "who", "how", "which", "show", "list", "find"]
            if any(word in message_lower.split() for word in question_words):
                return "sql_query"
            return "general"
    
    async def _handle_sql_query(self, message: str, context: Optional[Dict]) -> Dict[str, Any]:
        try:
            sql_result = await self.sql_generator.generate_sql(message, context)
            
            if sql_result.get("sql"):
                data = await self.bq_service.execute_query(
                    query=sql_result["sql"],
                    limit=100
                )
                
                response_message = self._format_sql_response(data, sql_result.get("explanation", ""))
                
                return {
                    "message": response_message,
                    "sql": sql_result["sql"],
                    "data": data[:10],
                    "metadata": {
                        "total_rows": len(data),
                        "query_type": "sql",
                        "tables_used": sql_result.get("tables", [])
                    }
                }
            else:
                return {
                    "message": "I couldn't generate a SQL query for your request. Could you please rephrase?",
                    "metadata": {"error": "sql_generation_failed"}
                }
        except Exception as e:
            return {
                "message": f"An error occurred while processing your query: {str(e)}",
                "metadata": {"error": str(e)}
            }
    
    async def _handle_log_search(self, message: str, context: Optional[Dict]) -> Dict[str, Any]:
        try:
            query = self._extract_log_query(message)
            results = await self.es_service.search_logs(
                query=query,
                size=50
            )
            
            response_message = self._format_log_response(results)
            
            return {
                "message": response_message,
                "data": results["hits"][:10],
                "metadata": {
                    "total_hits": results["total"],
                    "query_type": "logs",
                    "query": query
                }
            }
        except Exception as e:
            return {
                "message": f"An error occurred while searching logs: {str(e)}",
                "metadata": {"error": str(e)}
            }
    
    async def _handle_general_chat(self, message: str, context: Optional[Dict]) -> Dict[str, Any]:
        if not self.client:
            return {
                "message": "Chat service is not configured. Please set up Anthropic API key.",
                "metadata": {"error": "anthropic_not_configured"}
            }
        
        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",  # Using Haiku for faster responses
                max_tokens=1000,
                messages=[{"role": "user", "content": message}]
            )
            
            return {
                "message": response.content[0].text,
                "metadata": {"query_type": "general"}
            }
        except Exception as e:
            return {
                "message": f"An error occurred: {str(e)}",
                "metadata": {"error": str(e)}
            }
    
    def _extract_log_query(self, message: str) -> str:
        patterns = [
            r"search for (.*)",
            r"find logs? (?:with|containing|about) (.*)",
            r"show me (?:logs? )?(?:with|containing|about) (.*)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return message
    
    def _format_sql_response(self, data: List[Dict], explanation: str) -> str:
        if not data:
            return "The query returned no results."
        
        response = f"Found {len(data)} results. "
        if explanation:
            response += explanation + "\n\n"
        
        if len(data) <= 5:
            response += "Here are the results:\n"
            for i, row in enumerate(data, 1):
                response += f"{i}. {json.dumps(row, indent=2)}\n"
        else:
            response += f"Showing first 5 of {len(data)} results:\n"
            for i, row in enumerate(data[:5], 1):
                response += f"{i}. {json.dumps(row, indent=2)}\n"
        
        return response
    
    def _format_log_response(self, results: Dict) -> str:
        total = results.get("total", 0)
        hits = results.get("hits", [])
        
        if total == 0:
            return "No logs found matching your query."
        
        response = f"Found {total} log entries. "
        
        if len(hits) <= 5:
            response += "Here are the results:\n"
            for i, hit in enumerate(hits, 1):
                response += f"{i}. [{hit.get('timestamp', 'N/A')}] {hit.get('message', 'N/A')}\n"
        else:
            response += f"Showing first 5 of {total} results:\n"
            for i, hit in enumerate(hits[:5], 1):
                response += f"{i}. [{hit.get('timestamp', 'N/A')}] {hit.get('message', 'N/A')}\n"
        
        return response