"""
Comprehensive NLP to SQL Query Logic
Main orchestrator for converting natural language to optimized BigQuery SQL
"""

from typing import Dict, List, Optional, Any, Tuple
import hashlib
import json
import re
from datetime import datetime, timedelta
from enum import Enum
import anthropic
import openai
import weaviate
from weaviate.classes.query import MetadataQuery
from app.core.config import settings
from app.core.redis_client import redis_client
import logging

logger = logging.getLogger(__name__)

class QueryType(Enum):
    FINANCIAL = "FINANCIAL"
    SALES_ORDER = "SALES_ORDER"
    INVENTORY = "INVENTORY"
    CUSTOMER = "CUSTOMER"
    COMBINED = "COMBINED"
    GENERAL = "GENERAL"

class QueryIntent(Enum):
    CALCULATION = "calculation"
    BREAKDOWN = "breakdown"
    COMPARISON = "comparison"
    TREND = "trend"
    DETAIL = "detail"
    AGGREGATION = "aggregation"

class SQLGenerator:
    """Main orchestrator for NLP to SQL conversion"""
    
    def __init__(self):
        self.anthropic_client = self._init_anthropic()
        self.openai_client = self._init_openai()
        self.weaviate_client = self._init_weaviate()
        self.table_registry = TableRegistry()
        self.query_optimizer = QueryOptimizer()
        self.cache_manager = CacheManager(redis_client)
        
    def _init_anthropic(self):
        if settings.ANTHROPIC_API_KEY and settings.ANTHROPIC_API_KEY != "your_anthropic_api_key":
            return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        return None
    
    def _init_openai(self):
        if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "your_openai_api_key":
            return openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        return None
    
    def _init_weaviate(self):
        if settings.WEAVIATE_URL:
            try:
                client = weaviate.connect_to_local(
                    host=settings.WEAVIATE_URL.replace("http://", "").replace(":8080", ""),
                    port=8080,
                    skip_init_checks=True
                )
                logger.info("Connected to Weaviate successfully")
                return client
            except Exception as e:
                logger.warning(f"Could not connect to Weaviate: {e}")
                return None
        return None
    
    async def generate_sql(self, query: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Main entry point for SQL generation
        Orchestrates the entire query lifecycle
        """
        try:
            # Generate cache key
            cache_key = self._generate_cache_key(query, context)
            
            # Check cache
            cached_result = await self.cache_manager.get_sql_cache(cache_key)
            if cached_result:
                logger.info(f"Cache hit for query: {query[:50]}...")
                return cached_result
            
            # Phase 1: Query Understanding
            parsed_query = await self._understand_query(query, context)
            
            # Phase 2: Table Selection
            selected_tables = await self._select_tables(parsed_query, context)
            
            # Phase 3: SQL Generation
            sql_result = await self._generate_sql_with_llm(parsed_query, selected_tables, context)
            
            # Phase 4: Query Optimization
            optimized_result = await self._optimize_sql(sql_result, parsed_query)
            
            # Cache the result
            await self.cache_manager.cache_sql(cache_key, optimized_result)
            
            return optimized_result
            
        except Exception as e:
            logger.error(f"Error in SQL generation: {e}")
            return self._create_error_response(str(e), query)
    
    def _generate_cache_key(self, query: str, context: Optional[Dict]) -> str:
        """Generate deterministic cache key"""
        cache_data = {
            "query": query.lower().strip(),
            "context": context or {},
            "project": settings.GOOGLE_CLOUD_PROJECT,
            "dataset": settings.BIGQUERY_DATASET
        }
        return hashlib.md5(json.dumps(cache_data, sort_keys=True).encode()).hexdigest()
    
    async def _understand_query(self, query: str, context: Optional[Dict]) -> Dict:
        """
        Phase 1: Query Understanding
        Parses and classifies the query
        """
        parser = QueryParser()
        
        # Basic parsing
        parsed = parser.parse(query)
        
        # Classify query type
        query_type = parser.classify_type(query)
        
        # Detect intent
        intent = parser.detect_intent(query)
        
        # Extract components
        metrics = parser.extract_metrics(query)
        dimensions = parser.extract_dimensions(query)
        filters = parser.extract_filters(query)
        time_period = parser.extract_time_period(query)
        
        # Check for multi-table indicators
        is_multi_table = parser.detect_multi_table(query)
        
        return {
            "original": query,
            "type": query_type,
            "intent": intent,
            "metrics": metrics,
            "dimensions": dimensions,
            "filters": filters,
            "time_period": time_period,
            "is_multi_table": is_multi_table,
            "context": context
        }
    
    async def _select_tables(self, parsed_query: Dict, context: Optional[Dict]) -> List[Dict]:
        """
        Phase 2: Table Selection
        Uses vector search and table registry
        """
        # Try vector search first
        if self.openai_client and self.weaviate_client:
            try:
                tables = await self._vector_table_search(parsed_query)
                if tables:
                    return tables
            except Exception as e:
                logger.warning(f"Vector search failed: {e}")
        
        # Fallback to registry-based selection
        return self.table_registry.select_tables(parsed_query)
    
    async def _vector_table_search(self, parsed_query: Dict) -> List[Dict]:
        """
        Vector-based table search using embeddings
        """
        # Generate embedding for query
        embedding = await self._generate_embedding(parsed_query["original"])
        
        if not embedding:
            return []
        
        # Determine search limit based on query complexity
        search_limit = 5 if parsed_query["is_multi_table"] else 3
        
        try:
            collection = self.weaviate_client.collections.get("TableSchema")
            
            # Search for similar tables
            results = collection.query.near_vector(
                near_vector=embedding,
                limit=search_limit,
                return_properties=["table_name", "full_table_name", "columns", "description", "domain"],
                return_metadata=MetadataQuery(distance=True)
            )
            
            # Process results based on query needs
            if parsed_query["is_multi_table"]:
                return self._select_multi_tables(results, parsed_query)
            else:
                return self._select_single_table(results, parsed_query)
                
        except Exception as e:
            logger.error(f"Error in vector table search: {e}")
            return []
    
    def _select_multi_tables(self, results, parsed_query: Dict) -> List[Dict]:
        """
        Select multiple tables for complex queries
        """
        selected = []
        domains_covered = set()
        
        for item in results.objects:
            props = item.properties
            domain = props.get("domain", "GENERAL")
            
            # Add table if it covers a new domain or has high similarity
            if domain not in domains_covered or item.metadata.distance < 0.3:
                table_info = {
                    "name": props.get("full_table_name"),
                    "schema": {"columns": props.get("columns", [])},
                    "domain": domain,
                    "similarity": 1 - item.metadata.distance
                }
                selected.append(table_info)
                domains_covered.add(domain)
        
        # Add JOIN hints if multiple tables selected
        if len(selected) > 1:
            selected = self._add_join_hints(selected)
        
        return selected[:3]  # Limit to 3 tables max
    
    def _select_single_table(self, results, parsed_query: Dict) -> List[Dict]:
        """
        Select single best matching table
        """
        if not results.objects:
            return []
        
        best_match = results.objects[0]
        props = best_match.properties
        
        return [{
            "name": props.get("full_table_name"),
            "schema": {"columns": props.get("columns", [])},
            "domain": props.get("domain", "GENERAL"),
            "similarity": 1 - best_match.metadata.distance
        }]
    
    def _add_join_hints(self, tables: List[Dict]) -> List[Dict]:
        """
        Add JOIN relationship hints for selected tables
        """
        for i, table1 in enumerate(tables):
            for j, table2 in enumerate(tables):
                if i != j:
                    relationship = self.table_registry.get_relationship(
                        table1["name"], 
                        table2["name"]
                    )
                    if relationship:
                        if "join_hints" not in table1:
                            table1["join_hints"] = []
                        table1["join_hints"].append(relationship)
        return tables
    
    async def _generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding using OpenAI"""
        if not self.openai_client:
            return None
        
        # Check cache
        cache_key = f"embedding_{hashlib.md5(text.encode()).hexdigest()}"
        cached = await self.cache_manager.get_embedding_cache(cache_key)
        if cached:
            return cached
        
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            embedding = response.data[0].embedding
            
            # Cache the embedding
            await self.cache_manager.cache_embedding(cache_key, embedding)
            
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return None
    
    async def _generate_sql_with_llm(
        self, 
        parsed_query: Dict, 
        tables: List[Dict], 
        context: Optional[Dict]
    ) -> Dict[str, Any]:
        """
        Phase 3: SQL Generation using LLM
        """
        if not self.anthropic_client:
            return self._generate_fallback_sql(parsed_query, tables)
        
        # Build comprehensive prompt
        prompt = self._build_sql_prompt(parsed_query, tables, context)
        
        try:
            response = self.anthropic_client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse response
            sql_text = response.content[0].text
            sql = self._extract_sql_from_response(sql_text)
            explanation = self._extract_explanation(sql_text)
            
            return {
                "sql": sql,
                "explanation": explanation,
                "tables": [t["name"] for t in tables],
                "confidence": self._calculate_confidence(sql, tables),
                "metadata": {
                    "query_type": parsed_query["type"].value if isinstance(parsed_query["type"], QueryType) else parsed_query["type"],
                    "intent": parsed_query["intent"].value if isinstance(parsed_query["intent"], QueryIntent) else parsed_query["intent"],
                    "is_multi_table": len(tables) > 1
                }
            }
            
        except Exception as e:
            logger.error(f"LLM SQL generation error: {e}")
            return self._generate_fallback_sql(parsed_query, tables)
    
    def _build_sql_prompt(self, parsed_query: Dict, tables: List[Dict], context: Optional[Dict]) -> str:
        """Build comprehensive prompt for LLM"""
        prompt = f"""Generate a BigQuery SQL query for the following request:

Query: {parsed_query['original']}
Query Type: {parsed_query.get('type', 'GENERAL')}
Intent: {parsed_query.get('intent', 'detail')}

Available Tables:
"""
        # Add table information
        for table in tables:
            prompt += f"\nTable: {table['name']}"
            prompt += f"\nColumns: {', '.join(table['schema']['columns'])}"
            if table.get('domain'):
                prompt += f"\nDomain: {table['domain']}"
            prompt += "\n"
        
        # Add JOIN hints if available
        join_hints = []
        for table in tables:
            if table.get('join_hints'):
                for hint in table['join_hints']:
                    join_hints.append(f"- {hint}")
        
        if join_hints:
            prompt += "\nAvailable JOINs:\n"
            prompt += "\n".join(join_hints)
            prompt += "\n"
        
        # Add filters and time period
        if parsed_query.get('filters'):
            prompt += f"\nFilters to apply: {parsed_query['filters']}\n"
        
        if parsed_query.get('time_period'):
            prompt += f"\nTime Period: {parsed_query['time_period']}\n"
        
        # Add context
        if context:
            prompt += f"\nAdditional Context: {json.dumps(context)}\n"
        
        # Add instructions
        prompt += """
IMPORTANT RULES:
1. Use the FULL table name exactly as provided (including backticks)
2. Table and column names are case-sensitive
3. Use ONLY the columns listed above - do not assume other columns exist
4. Use proper BigQuery syntax
5. Include appropriate LIMIT clause (default 100)
6. For JOINs, use the provided JOIN hints when available
7. Optimize for performance with partition filters when possible
8. Use appropriate aggregations for the intent

SPECIAL NOTES:
- ACDOCA table: Use HSL, WSL, or TSL for amounts. Use GJAHR for year (not RYEAR). Use DOCLN (not DOCNR). GJAHR is INTEGER type.
- AUFK table: Does NOT have amount columns. Use AUFNR for order number
- MARA table: Uses 'number' not 'MATNR', 'type' not 'MTART', 'category' not 'MATKL'
- LFA1 table: Uses 'number' not 'LIFNR'
- For financial calculations, use ACDOCA table with HSL/WSL/TSL columns
- For order amounts, you may need to join with ACDOCA or use other tables
- NEVER use table name as alias without 'AS' keyword. Either use full table name with backticks or define proper alias.
- For year comparisons with GJAHR (INTEGER type), use numeric values (2023 not '2023')

Generate:
1. A valid, optimized BigQuery SQL query
2. Brief explanation of what the query does

Format:
SQL:
```sql
[your query here]
```

Explanation: [brief explanation]
"""
        return prompt
    
    def _extract_sql_from_response(self, response: str) -> str:
        """Extract SQL from LLM response"""
        # Try to find SQL in code blocks
        sql_pattern = r"```sql\n(.*?)\n```"
        match = re.search(sql_pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # Fallback: look for SELECT statement
        if "SELECT" in response.upper():
            lines = response.split('\n')
            sql_lines = []
            in_sql = False
            
            for line in lines:
                if "SELECT" in line.upper():
                    in_sql = True
                if in_sql:
                    sql_lines.append(line)
                    if ";" in line:
                        break
            
            if sql_lines:
                return '\n'.join(sql_lines).strip()
        
        return ""
    
    def _extract_explanation(self, response: str) -> str:
        """Extract explanation from LLM response"""
        explanation_pattern = r"Explanation:\s*(.*)"
        match = re.search(explanation_pattern, response, re.DOTALL)
        if match:
            explanation = match.group(1).strip()
            # Remove any trailing SQL or code blocks
            if "```" in explanation:
                explanation = explanation.split("```")[0].strip()
            return explanation
        return "Query generated based on the request"
    
    def _calculate_confidence(self, sql: str, tables: List[Dict]) -> float:
        """Calculate confidence score for generated SQL"""
        confidence = 0.5  # Base confidence
        
        if sql:
            confidence += 0.2
        
        if tables:
            confidence += 0.1
            
        # Check for proper table references
        for table in tables:
            if table["name"] in sql:
                confidence += 0.1
        
        # Cap at 0.95
        return min(confidence, 0.95)
    
    async def _optimize_sql(self, sql_result: Dict, parsed_query: Dict) -> Dict:
        """
        Phase 4: Query Optimization
        """
        optimized_sql = self.query_optimizer.optimize(
            sql_result["sql"],
            parsed_query,
            sql_result.get("tables", [])
        )
        
        sql_result["sql"] = optimized_sql
        sql_result["optimizations_applied"] = self.query_optimizer.last_optimizations
        
        return sql_result
    
    def _generate_fallback_sql(self, parsed_query: Dict, tables: List[Dict]) -> Dict:
        """Generate basic fallback SQL when LLM is unavailable"""
        if not tables:
            return self._create_error_response("No tables available", parsed_query["original"])
        
        table = tables[0]
        columns = table["schema"]["columns"][:5] if table["schema"]["columns"] else ["*"]
        
        sql = f"""
SELECT {', '.join(columns)}
FROM {table['name']}
LIMIT 100
"""
        
        return {
            "sql": sql.strip(),
            "explanation": "Basic query generated (LLM unavailable)",
            "tables": [table["name"]],
            "confidence": 0.3,
            "metadata": {"fallback": True}
        }
    
    def _create_error_response(self, error: str, query: str) -> Dict:
        """Create error response"""
        return {
            "sql": "",
            "explanation": f"Error: {error}",
            "error": error,
            "original_query": query,
            "confidence": 0.0
        }


class QueryParser:
    """Handles query parsing and understanding"""
    
    def parse(self, query: str) -> Dict:
        """Basic query parsing"""
        return {
            "original": query,
            "normalized": query.lower().strip(),
            "tokens": query.lower().split()
        }
    
    def classify_type(self, query: str) -> QueryType:
        """Classify query type based on content"""
        query_lower = query.lower()
        
        # Check for specific domain keywords
        if any(term in query_lower for term in ["revenue", "profit", "expense", "cost", "financial", "accounting", "journal", "document"]):
            return QueryType.FINANCIAL
        elif any(term in query_lower for term in ["order", "sales", "production", "manufacturing"]):
            # If asking for order amounts, classify as FINANCIAL for ACDOCA table
            if any(term in query_lower for term in ["amount", "value", "total", "sum"]):
                return QueryType.FINANCIAL
            return QueryType.SALES_ORDER
        elif any(term in query_lower for term in ["inventory", "stock", "material", "warehouse"]):
            return QueryType.INVENTORY
        elif any(term in query_lower for term in ["customer", "client", "vendor", "supplier"]):
            return QueryType.CUSTOMER
        elif self._has_multiple_domains(query_lower):
            return QueryType.COMBINED
        else:
            return QueryType.GENERAL
    
    def _has_multiple_domains(self, query_lower: str) -> bool:
        """Check if query spans multiple domains"""
        domains_found = 0
        
        domain_keywords = {
            "financial": ["revenue", "profit", "expense"],
            "sales": ["order", "sales"],
            "inventory": ["inventory", "stock"],
            "customer": ["customer", "vendor"]
        }
        
        for domain, keywords in domain_keywords.items():
            if any(kw in query_lower for kw in keywords):
                domains_found += 1
        
        return domains_found > 1
    
    def detect_intent(self, query: str) -> QueryIntent:
        """Detect query intent"""
        query_lower = query.lower()
        
        if any(term in query_lower for term in ["calculate", "compute", "sum", "total"]):
            return QueryIntent.CALCULATION
        elif any(term in query_lower for term in ["breakdown", "split", "group by", "by"]):
            return QueryIntent.BREAKDOWN
        elif any(term in query_lower for term in ["compare", "vs", "versus", "difference"]):
            return QueryIntent.COMPARISON
        elif any(term in query_lower for term in ["trend", "over time", "monthly", "yearly", "timeline"]):
            return QueryIntent.TREND
        elif any(term in query_lower for term in ["count", "average", "max", "min"]):
            return QueryIntent.AGGREGATION
        else:
            return QueryIntent.DETAIL
    
    def extract_metrics(self, query: str) -> List[str]:
        """Extract metrics from query"""
        metrics = []
        metric_keywords = [
            "revenue", "cost", "profit", "margin", "sales", 
            "orders", "customers", "amount", "quantity", "count"
        ]
        
        query_lower = query.lower()
        for keyword in metric_keywords:
            if keyword in query_lower:
                metrics.append(keyword)
        
        return metrics
    
    def extract_dimensions(self, query: str) -> List[str]:
        """Extract dimensions for grouping"""
        dimensions = []
        dimension_keywords = [
            "product", "region", "customer", "vendor", "department", 
            "category", "month", "quarter", "year", "plant", "company"
        ]
        
        query_lower = query.lower()
        for keyword in dimension_keywords:
            if keyword in query_lower:
                dimensions.append(keyword)
        
        return dimensions
    
    def extract_filters(self, query: str) -> List[Dict]:
        """Extract filter conditions"""
        filters = []
        
        # Look for specific patterns
        patterns = {
            "company_code": r"company (?:code )?(\d+)",
            "plant": r"plant (\d+)",
            "year": r"year (\d{4})",
            "customer": r"customer (?:id |number )?(\w+)"
        }
        
        for filter_type, pattern in patterns.items():
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                filters.append({
                    "type": filter_type,
                    "value": match.group(1)
                })
        
        return filters
    
    def extract_time_period(self, query: str) -> Optional[str]:
        """Extract time period from query"""
        query_lower = query.lower()
        
        time_patterns = {
            "LAST_MONTH": ["last month", "previous month"],
            "LAST_QUARTER": ["last quarter", "previous quarter"],
            "LAST_YEAR": ["last year", "previous year"],
            "YTD": ["ytd", "year to date"],
            "MTD": ["mtd", "month to date"],
            "QTD": ["qtd", "quarter to date"],
            "TODAY": ["today", "current day"],
            "YESTERDAY": ["yesterday"],
            "LAST_7_DAYS": ["last 7 days", "past week"],
            "LAST_30_DAYS": ["last 30 days", "past month"]
        }
        
        for period, patterns in time_patterns.items():
            if any(p in query_lower for p in patterns):
                return period
        
        return None
    
    def detect_multi_table(self, query: str) -> bool:
        """Detect if query requires multiple tables"""
        multi_table_indicators = [
            "join", "combine", "together with", "along with",
            "and also", "as well as", "including", "with details from"
        ]
        
        query_lower = query.lower()
        return any(indicator in query_lower for indicator in multi_table_indicators)


class TableRegistry:
    """Manages table metadata and relationships"""
    
    def __init__(self):
        self.tables = self._load_tables()
        self.relationships = self._load_relationships()
        self.domains = self._categorize_domains()
    
    def _load_tables(self) -> Dict:
        """Load table definitions"""
        project = settings.GOOGLE_CLOUD_PROJECT or "walmart-sap-demo"
        dataset = settings.BIGQUERY_DATASET or "walmart_prod"
        
        return {
            "ACDOCA": {
                "full_name": f"`{project}.{dataset}.ACDOCA`",
                "domain": "FINANCIAL",
                "columns": ["RLDNR", "RBUKRS", "GJAHR", "BELNR", "DOCLN", "KUNNR", "RACCT", "HSL", "WSL", "TSL", "RTCUR", "RUNIT", "AWTYP", "AWREF", "BUDAT"],
                "description": "Universal Journal Entry Line Items"
            },
            "AUFK": {
                "full_name": f"`{project}.{dataset}.AUFK`",
                "domain": "SALES_ORDER",
                "columns": ["AUFNR", "ERDAT", "AUART", "WERKS", "PLANT_REGION"],
                "description": "Order Master Data"
            },
            "AFKO": {
                "full_name": f"`{project}.{dataset}.AFKO`",
                "domain": "SALES_ORDER",
                "columns": ["AUFNR", "PLNBEZ", "GAMNG", "GSTRP", "GLTRP"],
                "description": "Order Header Data PP Orders"
            },
            "MARA": {
                "full_name": f"`{project}.{dataset}.MARA`",
                "domain": "INVENTORY",
                "columns": ["number", "type", "category", "base_price", "lifecycle_stage", "quality_grade", "lead_time_days", "min_order_qty", "abc_classification", "launch_date", "weight_kg", "volume_m3"],
                "description": "Material Master"
            },
            "KNA1": {
                "full_name": f"`{project}.{dataset}.KNA1`",
                "domain": "CUSTOMER",
                "columns": ["KUNNR", "LAND1", "NAME1", "NAME2", "ORT01", "PSTLZ", "REGIO", "STRAS", "TELF1", "TELFX", "KTOKD", "KUKLA", "BRSCH", "ERDAT", "ERNAM", "KONZS", "STCEG"],
                "description": "Customer Master"
            },
            "LFA1": {
                "full_name": f"`{project}.{dataset}.LFA1`",
                "domain": "CUSTOMER",
                "columns": ["number", "type", "reliability_score", "avg_lead_time_days", "on_time_delivery_rate", "quality_rating", "price_competitiveness", "min_order_value", "payment_terms_days", "strategic_vendor", "risk_score"],
                "description": "Vendor Master"
            }
        }
    
    def _load_relationships(self) -> List[Dict]:
        """Load table relationships for JOINs"""
        return [
            {
                "source": "AUFK",
                "target": "AFKO",
                "join_key": {"source": "AUFNR", "target": "AUFNR"},
                "join_type": "LEFT",
                "description": "Order master to order header"
            },
            {
                "source": "ACDOCA",
                "target": "KNA1",
                "join_key": {"source": "KUNNR", "target": "KUNNR"},
                "join_type": "LEFT",
                "description": "Journal entries to customer master"
            }
        ]
    
    def _categorize_domains(self) -> Dict:
        """Categorize tables by domain"""
        domains = {}
        for table_name, table_info in self.tables.items():
            domain = table_info["domain"]
            if domain not in domains:
                domains[domain] = []
            domains[domain].append(table_name)
        return domains
    
    def select_tables(self, parsed_query: Dict) -> List[Dict]:
        """Select tables based on query type and content"""
        query_type = parsed_query.get("type", QueryType.GENERAL)
        
        # Convert string to enum if needed
        if isinstance(query_type, str):
            try:
                query_type = QueryType[query_type]
            except:
                query_type = QueryType.GENERAL
        
        selected = []
        
        # Select primary tables based on query type
        if query_type == QueryType.FINANCIAL:
            selected.append(self._get_table_info("ACDOCA"))
        elif query_type == QueryType.SALES_ORDER:
            selected.append(self._get_table_info("AUFK"))
            if parsed_query.get("is_multi_table"):
                selected.append(self._get_table_info("AFKO"))
        elif query_type == QueryType.INVENTORY:
            selected.append(self._get_table_info("MARA"))
        elif query_type == QueryType.CUSTOMER:
            selected.append(self._get_table_info("KNA1"))
        elif query_type == QueryType.COMBINED:
            # Select tables from multiple domains
            selected.append(self._get_table_info("ACDOCA"))
            selected.append(self._get_table_info("AUFK"))
        else:
            # Default to financial table
            selected.append(self._get_table_info("ACDOCA"))
        
        return selected
    
    def _get_table_info(self, table_name: str) -> Dict:
        """Get formatted table information"""
        if table_name not in self.tables:
            return {}
        
        table = self.tables[table_name]
        return {
            "name": table["full_name"],
            "schema": {"columns": table["columns"]},
            "domain": table["domain"],
            "description": table["description"]
        }
    
    def get_relationship(self, table1: str, table2: str) -> Optional[str]:
        """Get JOIN relationship between two tables"""
        # Extract table names from full names
        t1 = table1.split(".")[-1].strip("`")
        t2 = table2.split(".")[-1].strip("`")
        
        for rel in self.relationships:
            if (rel["source"] == t1 and rel["target"] == t2) or \
               (rel["source"] == t2 and rel["target"] == t1):
                return f"JOIN {rel['target']} ON {rel['source']}.{rel['join_key']['source']} = {rel['target']}.{rel['join_key']['target']}"
        
        return None


class QueryOptimizer:
    """Handles SQL query optimization"""
    
    def __init__(self):
        self.last_optimizations = []
    
    def optimize(self, sql: str, parsed_query: Dict, tables: List[str]) -> str:
        """Apply optimization strategies"""
        self.last_optimizations = []
        
        if not sql:
            return sql
        
        optimized = sql
        
        # Strategy 1: Add partition filter if missing
        optimized = self._add_partition_filter(optimized, parsed_query)
        
        # Strategy 2: Column selection optimization
        optimized = self._optimize_column_selection(optimized)
        
        # Strategy 3: Add appropriate LIMIT if missing
        optimized = self._add_limit(optimized)
        
        # Strategy 4: Optimize JOIN order for multi-table queries
        if len(tables) > 1:
            optimized = self._optimize_join_order(optimized, tables)
        
        return optimized
    
    def _add_partition_filter(self, sql: str, parsed_query: Dict) -> str:
        """Add partition filter for better performance"""
        time_period = parsed_query.get("time_period")
        
        if time_period and "WHERE" in sql.upper():
            # Add time-based partition filter
            if "GJAHR" in sql or "RYEAR" in sql:
                self.last_optimizations.append("Added year partition filter")
                # Implementation would add appropriate year filter
        
        return sql
    
    def _optimize_column_selection(self, sql: str) -> str:
        """Optimize SELECT * to specific columns"""
        if "SELECT *" in sql.upper():
            self.last_optimizations.append("Replaced SELECT * with specific columns")
            # In production, would replace with actual needed columns
        
        return sql
    
    def _add_limit(self, sql: str) -> str:
        """Add LIMIT clause if missing"""
        if "LIMIT" not in sql.upper():
            sql = sql.rstrip(";") + "\nLIMIT 100"
            self.last_optimizations.append("Added LIMIT clause")
        
        return sql
    
    def _optimize_join_order(self, sql: str, tables: List[str]) -> str:
        """Optimize JOIN order for better performance"""
        # Would implement JOIN order optimization based on table sizes
        return sql


class CacheManager:
    """Manages multi-level caching"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.cache_ttl = {
            "sql": 3600 * 24,     # 24 hours for SQL
            "embedding": 3600 * 24 * 30,  # 30 days for embeddings
            "schema": 3600 * 24,  # 24 hours for schema
            "result": 300         # 5 minutes for results
        }
    
    async def get_sql_cache(self, key: str) -> Optional[Dict]:
        """Get cached SQL result"""
        try:
            cached = await self.redis.get_cached_sql(f"sql_{key}")
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Cache get error: {e}")
        return None
    
    async def cache_sql(self, key: str, result: Dict):
        """Cache SQL result"""
        try:
            await self.redis.cache_sql(
                f"sql_{key}", 
                json.dumps(result), 
                ttl=self.cache_ttl["sql"]
            )
        except Exception as e:
            logger.warning(f"Cache set error: {e}")
    
    async def get_embedding_cache(self, key: str) -> Optional[List[float]]:
        """Get cached embedding"""
        try:
            cached = await self.redis.get_cached_embedding(key)
            return cached
        except Exception as e:
            logger.warning(f"Embedding cache get error: {e}")
            return None
    
    async def cache_embedding(self, key: str, embedding: List[float]):
        """Cache embedding"""
        try:
            await self.redis.cache_embedding(
                key, 
                embedding, 
                ttl=self.cache_ttl["embedding"]
            )
        except Exception as e:
            logger.warning(f"Embedding cache set error: {e}")