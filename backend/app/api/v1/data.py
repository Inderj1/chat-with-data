from fastapi import APIRouter, HTTPException, Header
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from app.services.elasticsearch_service import ElasticsearchService
from app.services.bigquery_service import BigQueryService
from app.services.clerk_auth import verify_clerk_token

router = APIRouter()

es_service = ElasticsearchService()
bq_service = BigQueryService()

class SQLQueryRequest(BaseModel):
    query: str
    dataset: Optional[str] = None
    limit: Optional[int] = 1000

class LogQueryRequest(BaseModel):
    query: str
    index: str = "logs-*"
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    size: int = 100

@router.post("/query/sql")
async def execute_sql_query(
    request: SQLQueryRequest,
    authorization: Optional[str] = Header(None)
):
    if authorization:
        token = authorization.replace("Bearer ", "")
        try:
            await verify_clerk_token(token)
        except:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    try:
        results = await bq_service.execute_query(
            query=request.query,
            dataset=request.dataset,
            limit=request.limit
        )
        return {
            "success": True,
            "data": results,
            "row_count": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/query/logs")
async def query_logs(
    request: LogQueryRequest,
    authorization: Optional[str] = Header(None)
):
    if authorization:
        token = authorization.replace("Bearer ", "")
        try:
            await verify_clerk_token(token)
        except:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    try:
        results = await es_service.search_logs(
            query=request.query,
            index=request.index,
            start_time=request.start_time,
            end_time=request.end_time,
            size=request.size
        )
        return {
            "success": True,
            "data": results["hits"],
            "total": results["total"],
            "aggregations": results.get("aggregations", {})
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tables")
async def list_available_tables(authorization: Optional[str] = Header(None)):
    if authorization:
        token = authorization.replace("Bearer ", "")
        try:
            await verify_clerk_token(token)
        except:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    try:
        tables = await bq_service.list_tables()
        return {"tables": tables}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/indices")
async def list_elasticsearch_indices(authorization: Optional[str] = Header(None)):
    if authorization:
        token = authorization.replace("Bearer ", "")
        try:
            await verify_clerk_token(token)
        except:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    try:
        indices = await es_service.list_indices()
        return {"indices": indices}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))