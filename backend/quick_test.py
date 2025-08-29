#!/usr/bin/env python3
"""Quick test of sample queries"""

import asyncio
import sys
import json
sys.path.append('.')

from app.services.nlp_sql import NLPtoSQL
from app.services.bigquery_service import BigQueryService

async def test_queries():
    nlp_sql = NLPtoSQL()
    bq_service = BigQueryService()
    
    # Sample queries that should work with your data
    test_questions = [
        "Show me financial journal entries",
        "List the top 5 production orders",
        "Show me accounting documents with amounts",
        "What orders are in plant 1000?",
        "Show customer master data"
    ]
    
    print("Testing SQL Generation with Vector Embeddings\n")
    print("=" * 60)
    
    for question in test_questions:
        print(f"\n📝 Question: {question}")
        print("-" * 40)
        
        try:
            # Generate SQL
            sql_result = await nlp_sql.generate_sql(question)
            
            if sql_result.get("sql"):
                print(f"✅ Generated SQL:")
                print(f"   {sql_result['sql'][:200]}...")
                print(f"📊 Tables selected: {', '.join(sql_result.get('tables', []))}")
                
                # Try to execute (limited to 3 rows for testing)
                test_sql = sql_result['sql']
                # Add LIMIT if not present
                if 'LIMIT' not in test_sql.upper():
                    test_sql = test_sql.rstrip(';') + ' LIMIT 3'
                
                try:
                    results = await bq_service.execute_query(test_sql)
                    print(f"✅ Query executed! Returned {len(results)} rows")
                    if results:
                        first_row = dict(results[0])
                        print(f"   Sample: {json.dumps(first_row, default=str)[:150]}...")
                except Exception as e:
                    print(f"⚠️  Execution error: {str(e)[:100]}...")
            else:
                print(f"❌ No SQL generated")
                
        except Exception as e:
            print(f"❌ Error: {str(e)[:100]}...")
    
    # Cleanup
    if nlp_sql.weaviate_client:
        nlp_sql.weaviate_client.close()
    
    print("\n" + "=" * 60)
    print("✨ Test complete!")

if __name__ == "__main__":
    asyncio.run(test_queries())