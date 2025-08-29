#!/usr/bin/env python3
"""Test the comprehensive SQL Generator"""

import asyncio
import sys
import json
sys.path.append('.')

from app.services.sql_generator import SQLGenerator
from app.services.bigquery_service import BigQueryService

async def test_sql_generator():
    generator = SQLGenerator()
    bq_service = BigQueryService()
    
    # Test queries demonstrating different capabilities
    test_cases = [
        {
            "query": "Show me all accounting documents for company code 1000",
            "expected_type": "FINANCIAL",
            "description": "Financial query with filter"
        },
        {
            "query": "What are the top 10 orders by amount?",
            "expected_type": "SALES_ORDER", 
            "description": "Sales order aggregation"
        },
        {
            "query": "List production orders with their header details",
            "expected_type": "SALES_ORDER",
            "description": "Multi-table query with JOIN"
        },
        {
            "query": "Show customer master data",
            "expected_type": "CUSTOMER",
            "description": "Customer data query"
        },
        {
            "query": "Calculate total revenue last year",
            "expected_type": "FINANCIAL",
            "description": "Financial calculation with time period"
        },
        {
            "query": "Show inventory levels by material",
            "expected_type": "INVENTORY",
            "description": "Inventory query"
        }
    ]
    
    print("=" * 80)
    print("Testing Comprehensive SQL Generator")
    print("=" * 80)
    
    success_count = 0
    failure_count = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case['description']}")
        print(f"Query: {test_case['query']}")
        print("-" * 40)
        
        try:
            # Generate SQL
            result = await generator.generate_sql(test_case['query'])
            
            if result.get("sql"):
                print("✅ SQL Generated Successfully")
                print(f"   Tables: {', '.join(result.get('tables', []))}")
                print(f"   Confidence: {result.get('confidence', 0):.2f}")
                
                # Show metadata
                metadata = result.get("metadata", {})
                print(f"   Query Type: {metadata.get('query_type', 'Unknown')}")
                print(f"   Intent: {metadata.get('intent', 'Unknown')}")
                print(f"   Multi-Table: {metadata.get('is_multi_table', False)}")
                
                # Show SQL preview
                sql_preview = result['sql'][:150] + "..." if len(result['sql']) > 150 else result['sql']
                print(f"   SQL: {sql_preview}")
                
                # Try to execute (with limit for safety)
                test_sql = result['sql']
                if 'LIMIT' not in test_sql.upper():
                    test_sql = test_sql.rstrip(';') + ' LIMIT 3'
                
                try:
                    rows = await bq_service.execute_query(test_sql)
                    print(f"   ✅ Execution successful: {len(rows)} rows")
                    success_count += 1
                except Exception as e:
                    print(f"   ⚠️  Execution failed: {str(e)[:100]}")
                    failure_count += 1
                    
            else:
                print("❌ No SQL generated")
                if result.get("error"):
                    print(f"   Error: {result['error']}")
                failure_count += 1
                
        except Exception as e:
            print(f"❌ Error: {str(e)[:200]}")
            failure_count += 1
    
    # Show cache statistics
    print("\n" + "=" * 80)
    print("Test Summary")
    print("-" * 40)
    print(f"✅ Successful: {success_count}/{len(test_cases)}")
    print(f"❌ Failed: {failure_count}/{len(test_cases)}")
    
    # Test caching
    print("\n" + "=" * 80)
    print("Testing Cache Performance")
    print("-" * 40)
    
    test_query = "Show me all orders from last month"
    
    # First call (cache miss)
    import time
    start = time.time()
    result1 = await generator.generate_sql(test_query)
    time1 = time.time() - start
    print(f"First call (cache miss): {time1:.2f}s")
    
    # Second call (cache hit)
    start = time.time()
    result2 = await generator.generate_sql(test_query)
    time2 = time.time() - start
    print(f"Second call (cache hit): {time2:.2f}s")
    print(f"Speed improvement: {time1/time2:.1f}x faster")
    
    # Cleanup
    if generator.weaviate_client:
        generator.weaviate_client.close()
    
    print("\n" + "=" * 80)
    print("✨ Test Complete!")
    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(test_sql_generator())