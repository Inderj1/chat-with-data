#!/usr/bin/env python3
"""
Test script to verify vector embeddings and SQL generation with sample questions
"""

import asyncio
import sys
import json
from typing import List, Dict
from colorama import init, Fore, Style

# Add the current directory to path
sys.path.append('.')

from app.services.nlp_sql import NLPtoSQL
from app.services.bigquery_service import BigQueryService

# Initialize colorama for colored output
init(autoreset=True)

class QueryTester:
    def __init__(self):
        self.nlp_sql = NLPtoSQL()
        self.bq_service = BigQueryService()
        
    async def test_query(self, question: str, description: str):
        """Test a single query"""
        print(f"\n{Fore.CYAN}{'='*70}")
        print(f"{Fore.YELLOW}Test: {description}")
        print(f"{Fore.GREEN}Question: {question}")
        print(f"{Fore.CYAN}{'='*70}")
        
        try:
            # Generate SQL using NLP
            sql_result = await self.nlp_sql.generate_sql(question)
            
            if sql_result.get("sql"):
                print(f"\n{Fore.MAGENTA}Generated SQL:")
                print(f"{Fore.WHITE}{sql_result['sql']}")
                
                print(f"\n{Fore.MAGENTA}Tables Used:")
                for table in sql_result.get("tables", []):
                    print(f"  - {table}")
                
                print(f"\n{Fore.MAGENTA}Confidence: {sql_result.get('confidence', 0):.2f}")
                
                # Execute the query
                print(f"\n{Fore.YELLOW}Executing query...")
                try:
                    results = await self.bq_service.execute_query(
                        query=sql_result["sql"],
                        limit=5
                    )
                    
                    if results:
                        print(f"{Fore.GREEN}✅ Query executed successfully!")
                        print(f"{Fore.CYAN}Sample results (first 5 rows):")
                        for i, row in enumerate(results[:5], 1):
                            print(f"  {i}. {json.dumps(dict(row), default=str)[:200]}...")
                        print(f"\n{Fore.BLUE}Total rows returned: {len(results)}")
                    else:
                        print(f"{Fore.YELLOW}⚠️ Query returned no results")
                except Exception as e:
                    print(f"{Fore.RED}❌ Query execution failed: {e}")
            else:
                print(f"{Fore.RED}❌ Failed to generate SQL")
                
        except Exception as e:
            print(f"{Fore.RED}❌ Error: {e}")
    
    async def run_tests(self):
        """Run all test queries"""
        print(f"\n{Fore.CYAN}{'='*70}")
        print(f"{Fore.YELLOW}Starting BigQuery SQL Generation Tests")
        print(f"{Fore.CYAN}{'='*70}")
        
        # Test queries organized by category
        test_queries = [
            # Financial Queries
            {
                "question": "Show me the total amounts by fiscal year from financial documents",
                "description": "Financial data aggregation by year"
            },
            {
                "question": "What are the journal entries for company code 1000?",
                "description": "Journal entries filtered by company"
            },
            {
                "question": "Show me accounting documents from the last month",
                "description": "Recent accounting documents"
            },
            
            # Order Queries
            {
                "question": "List all production orders",
                "description": "Production order listing"
            },
            {
                "question": "Show me orders by plant",
                "description": "Orders grouped by plant"
            },
            {
                "question": "What maintenance orders exist?",
                "description": "Maintenance order query"
            },
            
            # Material/Product Queries
            {
                "question": "Show me material master data",
                "description": "Material master information"
            },
            {
                "question": "List products with their descriptions",
                "description": "Product catalog query"
            },
            
            # Customer/Vendor Queries
            {
                "question": "Show me customer information",
                "description": "Customer master data"
            },
            {
                "question": "List all vendors",
                "description": "Vendor master data"
            },
            
            # Sales Queries
            {
                "question": "Show me sales orders from this year",
                "description": "Current year sales orders"
            },
            {
                "question": "What are the billing documents?",
                "description": "Billing document query"
            },
            
            # Quality/Production Metrics
            {
                "question": "Show me quality inspection results",
                "description": "Quality data query"
            },
            {
                "question": "What are the production metrics?",
                "description": "Production KPIs"
            },
            
            # Complex Queries
            {
                "question": "Show me the top 10 accounts by transaction amount",
                "description": "Top accounts analysis"
            },
            {
                "question": "Calculate total revenue by month",
                "description": "Revenue time series"
            },
            {
                "question": "Find anomalies in the system",
                "description": "Anomaly detection query"
            }
        ]
        
        # Run each test
        successful = 0
        failed = 0
        
        for test in test_queries:
            await self.test_query(test["question"], test["description"])
            
            # Ask user if the query was successful
            user_input = input(f"\n{Fore.YELLOW}Was this query successful? (y/n/s to skip remaining): ").lower()
            if user_input == 'y':
                successful += 1
            elif user_input == 'n':
                failed += 1
            elif user_input == 's':
                break
            
            # Small delay between queries
            await asyncio.sleep(1)
        
        # Summary
        print(f"\n{Fore.CYAN}{'='*70}")
        print(f"{Fore.YELLOW}Test Summary")
        print(f"{Fore.CYAN}{'='*70}")
        print(f"{Fore.GREEN}Successful: {successful}")
        print(f"{Fore.RED}Failed: {failed}")
        print(f"{Fore.BLUE}Success Rate: {(successful/(successful+failed)*100 if (successful+failed) > 0 else 0):.1f}%")
        
        # Close connections
        if self.nlp_sql.weaviate_client:
            self.nlp_sql.weaviate_client.close()

async def main():
    """Main execution"""
    try:
        # Check if colorama is installed
        try:
            import colorama
        except ImportError:
            print("Installing colorama for colored output...")
            import subprocess
            subprocess.check_call([sys.executable, "-m", "pip", "install", "colorama"])
            from colorama import init, Fore, Style
            init(autoreset=True)
        
        tester = QueryTester()
        await tester.run_tests()
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Tests interrupted by user")
    except Exception as e:
        print(f"{Fore.RED}Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())