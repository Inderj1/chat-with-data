from typing import List, Dict, Optional, Any
from elasticsearch import AsyncElasticsearch
from app.core.config import settings
from datetime import datetime, timedelta

class ElasticsearchService:
    def __init__(self):
        self.client = None
        if settings.ELASTICSEARCH_HOST:
            try:
                self.client = AsyncElasticsearch(
                    hosts=[{
                        "host": settings.ELASTICSEARCH_HOST,
                        "port": settings.ELASTICSEARCH_PORT,
                        "scheme": "http"
                    }],
                    http_auth=(settings.ELASTICSEARCH_USERNAME, settings.ELASTICSEARCH_PASSWORD) 
                    if settings.ELASTICSEARCH_USERNAME else None
                )
            except Exception as e:
                print(f"Failed to initialize Elasticsearch client: {e}")
    
    async def search_logs(
        self,
        query: str,
        index: str = "logs-*",
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        size: int = 100
    ) -> Dict[str, Any]:
        if not self.client:
            return {"hits": [], "total": 0}
        
        try:
            must_clauses = []
            
            if query and query != "*":
                must_clauses.append({
                    "multi_match": {
                        "query": query,
                        "fields": ["message", "log", "error.message", "event.original"],
                        "type": "phrase_prefix"
                    }
                })
            
            if start_time or end_time:
                time_range = {}
                if start_time:
                    time_range["gte"] = start_time
                if end_time:
                    time_range["lte"] = end_time
                
                must_clauses.append({
                    "range": {
                        "@timestamp": time_range
                    }
                })
            
            body = {
                "query": {
                    "bool": {
                        "must": must_clauses if must_clauses else [{"match_all": {}}]
                    }
                },
                "size": size,
                "sort": [{"@timestamp": {"order": "desc"}}],
                "aggs": {
                    "log_levels": {
                        "terms": {
                            "field": "log.level.keyword",
                            "size": 10
                        }
                    },
                    "hosts": {
                        "terms": {
                            "field": "host.name.keyword",
                            "size": 10
                        }
                    }
                }
            }
            
            response = await self.client.search(index=index, body=body)
            
            hits = []
            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                hits.append({
                    "timestamp": source.get("@timestamp", ""),
                    "message": source.get("message", source.get("log", "")),
                    "level": source.get("log", {}).get("level", ""),
                    "host": source.get("host", {}).get("name", ""),
                    "source": source.get("source", ""),
                    "_id": hit["_id"],
                    "_index": hit["_index"]
                })
            
            return {
                "hits": hits,
                "total": response["hits"]["total"]["value"],
                "aggregations": response.get("aggregations", {})
            }
        except Exception as e:
            print(f"Elasticsearch search error: {e}")
            return {"hits": [], "total": 0, "error": str(e)}
    
    async def list_indices(self) -> List[Dict]:
        if not self.client:
            return []
        
        try:
            indices = await self.client.cat.indices(format="json")
            
            return [
                {
                    "name": idx["index"],
                    "health": idx["health"],
                    "status": idx["status"],
                    "docs_count": idx.get("docs.count", "0"),
                    "store_size": idx.get("store.size", "0")
                }
                for idx in indices
                if not idx["index"].startswith(".")
            ]
        except Exception as e:
            print(f"Error listing indices: {e}")
            return []
    
    async def get_index_mapping(self, index: str) -> Dict:
        if not self.client:
            return {}
        
        try:
            mapping = await self.client.indices.get_mapping(index=index)
            return mapping
        except Exception as e:
            print(f"Error getting index mapping: {e}")
            return {}
    
    async def aggregate_logs(
        self,
        index: str = "logs-*",
        field: str = "log.level.keyword",
        size: int = 10,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> Dict[str, Any]:
        if not self.client:
            return {}
        
        try:
            must_clauses = []
            
            if start_time or end_time:
                time_range = {}
                if start_time:
                    time_range["gte"] = start_time
                if end_time:
                    time_range["lte"] = end_time
                
                must_clauses.append({
                    "range": {
                        "@timestamp": time_range
                    }
                })
            
            body = {
                "query": {
                    "bool": {
                        "must": must_clauses if must_clauses else [{"match_all": {}}]
                    }
                },
                "size": 0,
                "aggs": {
                    "field_aggregation": {
                        "terms": {
                            "field": field,
                            "size": size
                        }
                    },
                    "timeline": {
                        "date_histogram": {
                            "field": "@timestamp",
                            "calendar_interval": "hour",
                            "min_doc_count": 0
                        }
                    }
                }
            }
            
            response = await self.client.search(index=index, body=body)
            
            return response.get("aggregations", {})
        except Exception as e:
            print(f"Aggregation error: {e}")
            return {}