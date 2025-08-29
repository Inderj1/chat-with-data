from typing import Dict, List, Optional, Any
import hashlib
import json
import anthropic
import openai
from app.core.config import settings
from app.core.redis_client import redis_client
import weaviate
from weaviate.classes.config import Configure

class NLPtoSQL:
    def __init__(self):
        self.anthropic_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY) if settings.ANTHROPIC_API_KEY else None
        self.openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
        self.weaviate_client = self._init_weaviate()
        self.financial_hierarchy = self._load_financial_hierarchy()
    
    def _init_weaviate(self):
        if settings.WEAVIATE_URL:
            try:
                client = weaviate.connect_to_local(
                    host=settings.WEAVIATE_URL.replace("http://", "").replace(":8080", ""),
                    port=8080,
                    skip_init_checks=True  # Skip gRPC checks
                )
                return client
            except Exception as e:
                print(f"Warning: Could not connect to Weaviate: {e}")
                return None
        return None
    
    def _load_financial_hierarchy(self) -> Dict:
        return {
            "L1": {
                "Gross Margin": {
                    "formula": "Revenue - COGS",
                    "gl_accounts": ["4000-4999", "5000-5999"]
                },
                "EBITDA": {
                    "formula": "Gross Margin - OPEX + D&A",
                    "gl_accounts": ["6000-6999", "7000-7999"]
                },
                "Net Income": {
                    "formula": "EBITDA - Interest - Taxes - D&A",
                    "gl_accounts": ["8000-8999", "9000-9999"]
                }
            },
            "L2": {
                "COGS": ["Direct Materials", "Direct Labor", "Manufacturing Overhead"],
                "OPEX": ["Sales & Marketing", "R&D", "G&A"],
                "Revenue": ["Product Revenue", "Service Revenue", "Other Revenue"]
            },
            "L3": {
                "gl_mapping": {
                    "4000-4099": "Product Revenue",
                    "4100-4199": "Service Revenue",
                    "5000-5499": "Direct Materials",
                    "5500-5999": "Direct Labor"
                }
            }
        }
    
    async def generate_sql(self, query: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        query_hash = hashlib.md5(f"{query}{json.dumps(context or {})}".encode()).hexdigest()
        
        cached_sql = await redis_client.get_cached_sql(query_hash)
        if cached_sql:
            return json.loads(cached_sql)
        
        parsed_query = self._parse_query(query)
        
        tables = await self._select_tables(parsed_query, context)
        
        sql_result = await self._generate_sql_with_llm(parsed_query, tables, context)
        
        optimized_sql = self._optimize_sql(sql_result["sql"])
        sql_result["sql"] = optimized_sql
        
        await redis_client.cache_sql(query_hash, json.dumps(sql_result), ttl=3600)
        
        return sql_result
    
    def _parse_query(self, query: str) -> Dict:
        query_lower = query.lower()
        
        query_type = "GENERAL"
        if any(term in query_lower for term in ["revenue", "profit", "margin", "ebitda"]):
            query_type = "FINANCIAL"
        elif any(term in query_lower for term in ["order", "sales", "customer"]):
            query_type = "SALES_ORDER"
        
        intent = "detail"
        if any(term in query_lower for term in ["calculate", "compute", "sum"]):
            intent = "calculation"
        elif any(term in query_lower for term in ["breakdown", "split", "by"]):
            intent = "breakdown"
        elif any(term in query_lower for term in ["trend", "over time", "monthly", "yearly"]):
            intent = "trend"
        elif any(term in query_lower for term in ["compare", "vs", "versus"]):
            intent = "comparison"
        
        time_period = None
        if "last month" in query_lower:
            time_period = "LAST_MONTH"
        elif "last quarter" in query_lower:
            time_period = "LAST_QUARTER"
        elif "last year" in query_lower:
            time_period = "LAST_YEAR"
        elif "ytd" in query_lower or "year to date" in query_lower:
            time_period = "YTD"
        
        return {
            "original": query,
            "type": query_type,
            "intent": intent,
            "time_period": time_period,
            "metrics": self._extract_metrics(query),
            "dimensions": self._extract_dimensions(query),
            "filters": self._extract_filters(query)
        }
    
    def _extract_metrics(self, query: str) -> List[str]:
        metrics = []
        metric_keywords = ["revenue", "cost", "profit", "margin", "sales", "orders", "customers"]
        query_lower = query.lower()
        
        for keyword in metric_keywords:
            if keyword in query_lower:
                metrics.append(keyword)
        
        return metrics
    
    def _extract_dimensions(self, query: str) -> List[str]:
        dimensions = []
        dimension_keywords = ["product", "region", "customer", "department", "category", "month", "quarter", "year"]
        query_lower = query.lower()
        
        for keyword in dimension_keywords:
            if keyword in query_lower:
                dimensions.append(keyword)
        
        return dimensions
    
    def _extract_filters(self, query: str) -> List[Dict]:
        filters = []
        return filters
    
    async def _select_tables(self, parsed_query: Dict, context: Optional[Dict]) -> List[Dict]:
        """Select relevant tables using vector similarity search"""
        # If we have both OpenAI and Weaviate, use vector search
        if self.openai_client and self.weaviate_client:
            try:
                # Generate embedding for the query
                query_embedding = await self._generate_embedding(parsed_query["original"])
                
                if query_embedding:
                    # Search for similar tables using vector embeddings
                    similar_tables = await self._search_similar_tables(query_embedding)
                    if similar_tables:
                        return similar_tables[:3]  # Return top 3 most relevant tables
            except Exception as e:
                print(f"Error in vector table selection: {e}")
        
        # Fallback to default tables based on query type
        return self._get_default_tables(parsed_query["type"])
    
    def _get_default_tables(self, query_type: str) -> List[Dict]:
        # Using actual Walmart BigQuery tables with correct project ID format and actual columns
        project = settings.GOOGLE_CLOUD_PROJECT or "walmart-sap-demo"
        dataset = settings.BIGQUERY_DATASET or "walmart_prod"
        
        default_tables = {
            "FINANCIAL": [
                {"name": f"`{project}.{dataset}.ACDOCA`", 
                 "schema": {"columns": ["RLDNR", "RBUKRS", "GJAHR", "BELNR", "HSL", "WSL", "TSL", "RACCT", "KUNNR", "BUDAT", "RTCUR"]}},
                {"name": f"`{project}.{dataset}.ACDOCA_PP`",
                 "schema": {"columns": ["RBUKRS", "GJAHR", "BELNR", "HSL", "RACCT"]}}
            ],
            "SALES_ORDER": [
                {"name": f"`{project}.{dataset}.AUFK`",
                 "schema": {"columns": ["AUFNR", "ERDAT", "AUART", "WERKS", "PLANT_REGION"]}},
                {"name": f"`{project}.{dataset}.AFKO`",
                 "schema": {"columns": ["AUFNR", "PLNBEZ", "STLBEZ", "BMENGE"]}}
            ],
            "GENERAL": [
                {"name": f"`{project}.{dataset}.ACDOCA`",
                 "schema": {"columns": ["RLDNR", "RBUKRS", "GJAHR", "BELNR", "HSL", "WSL", "TSL", "RACCT", "KUNNR", "BUDAT", "RTCUR"]}}
            ]
        }
        return default_tables.get(query_type, default_tables["GENERAL"])
    
    async def _generate_embedding(self, text: str) -> List[float]:
        text_hash = hashlib.md5(text.encode()).hexdigest()
        
        cached_embedding = await redis_client.get_cached_embedding(text_hash)
        if cached_embedding:
            return cached_embedding
        
        response = self.openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        
        embedding = response.data[0].embedding
        await redis_client.cache_embedding(text_hash, embedding)
        
        return embedding
    
    async def _search_similar_tables(self, embedding: List[float]) -> List[Dict]:
        """Search for similar tables using vector embeddings in Weaviate"""
        if not self.weaviate_client:
            return self._get_default_tables("GENERAL")
        
        try:
            collection = self.weaviate_client.collections.get("TableSchema")
            
            # Search for similar tables
            results = collection.query.near_vector(
                near_vector=embedding,
                limit=5,
                return_properties=["table_name", "full_table_name", "columns", "description"]
            )
            
            tables = []
            for item in results.objects:
                props = item.properties
                tables.append({
                    "name": props.get("full_table_name", props.get("table_name")),
                    "schema": {"columns": props.get("columns", [])}
                })
            
            return tables if tables else self._get_default_tables("GENERAL")
            
        except Exception as e:
            print(f"Error searching similar tables: {e}")
            return self._get_default_tables("GENERAL")
    
    async def _generate_sql_with_llm(
        self,
        parsed_query: Dict,
        tables: List[Dict],
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        if not self.anthropic_client:
            return self._generate_fallback_sql(parsed_query, tables)
        
        prompt = self._build_sql_prompt(parsed_query, tables, context)
        
        try:
            response = self.anthropic_client.messages.create(
                model="claude-3-haiku-20240307",  # Using Haiku for faster responses
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            sql_text = response.content[0].text
            
            sql = self._extract_sql_from_response(sql_text)
            
            return {
                "sql": sql,
                "explanation": self._extract_explanation(sql_text),
                "tables": [t["name"] for t in tables],
                "confidence": 0.9
            }
        except Exception as e:
            return self._generate_fallback_sql(parsed_query, tables)
    
    def _build_sql_prompt(self, parsed_query: Dict, tables: List[Dict], context: Optional[Dict]) -> str:
        prompt = f"""Generate a BigQuery SQL query for the following request:

Query: {parsed_query['original']}
Query Type: {parsed_query['type']}
Intent: {parsed_query['intent']}

Available Tables (use the FULL table name including backticks):
"""
        for table in tables:
            prompt += f"\nTable: {table['name']}\n"
            prompt += f"Columns: {', '.join(table['schema']['columns'])}\n"
        
        if parsed_query.get('time_period'):
            prompt += f"\nTime Period: {parsed_query['time_period']}\n"
        
        if context:
            prompt += f"\nAdditional Context: {json.dumps(context)}\n"
        
        prompt += """
IMPORTANT RULES:
1. Use the FULL table name exactly as shown above (including backticks and project.dataset.table format)
2. Table names are case-sensitive
3. Use proper BigQuery syntax
4. Include LIMIT clause to prevent large results
5. Join tables using appropriate keys when needed

Please generate:
1. A valid BigQuery SQL query
2. Brief explanation of what the query does

Format your response as:
SQL:
```sql
[your query here]
```

Explanation: [brief explanation]
"""
        return prompt
    
    def _extract_sql_from_response(self, response: str) -> str:
        import re
        sql_pattern = r"```sql\n(.*?)\n```"
        match = re.search(sql_pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        if "SELECT" in response:
            lines = response.split('\n')
            sql_lines = []
            in_sql = False
            for line in lines:
                if "SELECT" in line:
                    in_sql = True
                if in_sql:
                    sql_lines.append(line)
                    if ";" in line:
                        break
            return '\n'.join(sql_lines).strip()
        
        return ""
    
    def _extract_explanation(self, response: str) -> str:
        import re
        explanation_pattern = r"Explanation:\s*(.*)"
        match = re.search(explanation_pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""
    
    def _generate_fallback_sql(self, parsed_query: Dict, tables: List[Dict]) -> Dict[str, Any]:
        table_name = tables[0]["name"] if tables else f"`{settings.GOOGLE_CLOUD_PROJECT}.{settings.BIGQUERY_DATASET}.ACDOCA`"
        
        if parsed_query["type"] == "FINANCIAL":
            sql = f"""
SELECT 
    GJAHR as year,
    SUM(HSL) as total_amount,
    RACCT as account
FROM {table_name}
WHERE GJAHR >= EXTRACT(YEAR FROM DATE_SUB(CURRENT_DATE(), INTERVAL 12 MONTH))
GROUP BY year, account
ORDER BY year DESC
LIMIT 100
"""
        elif parsed_query["type"] == "SALES_ORDER":
            # For AUFK table, we only have AUFNR, ERDAT, AUART, WERKS, PLANT_REGION
            sql = f"""
SELECT 
    COUNT(DISTINCT AUFNR) as total_orders,
    WERKS as plant,
    AUART as order_type,
    PLANT_REGION as region
FROM {table_name}
GROUP BY plant, order_type, region
ORDER BY total_orders DESC
LIMIT 100
"""
        else:
            sql = f"""
SELECT *
FROM {table_name}
LIMIT 100
"""
        
        return {
            "sql": sql.strip(),
            "explanation": "Generated a basic query based on the table structure",
            "tables": [table_name],
            "confidence": 0.5
        }
    
    def _optimize_sql(self, sql: str) -> str:
        if not sql:
            return ""
        
        optimizations = [
            ("SELECT *", "SELECT specific_columns"),
            ("WHERE 1=1 AND", "WHERE"),
        ]
        
        optimized = sql
        for pattern, replacement in optimizations:
            if pattern == "SELECT *":
                continue
            optimized = optimized.replace(pattern, replacement)
        
        return optimized.strip()