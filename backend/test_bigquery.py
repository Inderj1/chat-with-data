#!/usr/bin/env python3
import asyncio
import sys
import os
sys.path.append('.')
from app.services.bigquery_service import BigQueryService

async def test_bigquery():
    service = BigQueryService()
    
    if not service.client:
        print("❌ BigQuery client failed to initialize")
        return False
    
    print("✅ BigQuery client initialized successfully")
    print(f"   Project: {service.project}")
    print(f"   Dataset: {service.dataset}")
    
    # Test a simple query
    query = f"""
    SELECT table_name 
    FROM `{service.project}.{service.dataset}.INFORMATION_SCHEMA.TABLES` 
    LIMIT 5
    """
    
    try:
        results = await service.execute_query(query)
        print(f"✅ Query executed successfully, returned {len(results)} rows")
        return True
    except Exception as e:
        print(f"❌ Query failed: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(test_bigquery())