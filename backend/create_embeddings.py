#!/usr/bin/env python3
"""
Script to create vector embeddings for BigQuery table schemas and store them in Weaviate.
This enables semantic search for table selection during SQL generation.
"""

import asyncio
import json
import os
import sys
from typing import List, Dict, Any
from datetime import datetime

# Add the current directory to path
sys.path.append('.')

from google.cloud import bigquery
import weaviate
from weaviate.classes.config import Configure, Property, DataType, VectorDistances
import openai
from app.core.config import settings

class TableEmbeddingCreator:
    def __init__(self):
        # Initialize BigQuery client
        self.bq_client = bigquery.Client(project=settings.GOOGLE_CLOUD_PROJECT)
        
        # Initialize Weaviate client (skip gRPC, use HTTP only)
        self.weaviate_client = weaviate.connect_to_local(
            host="localhost",
            port=8080,
            skip_init_checks=True
        )
        
        # Initialize OpenAI client for embeddings
        self.openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        
        self.project = settings.GOOGLE_CLOUD_PROJECT
        self.dataset = settings.BIGQUERY_DATASET
        
    def create_weaviate_schema(self):
        """Create Weaviate collection for storing table metadata and embeddings"""
        try:
            # Check if collection already exists
            collections = self.weaviate_client.collections.list_all()
            if "TableSchema" in [c.name for c in collections]:
                print("❗ TableSchema collection already exists. Deleting and recreating...")
                self.weaviate_client.collections.delete("TableSchema")
            
            # Create the collection with vector index
            self.weaviate_client.collections.create(
                name="TableSchema",
                vectorizer_config=Configure.Vectorizer.none(),  # We'll provide our own vectors
                vector_index_config=Configure.VectorIndex.hnsw(
                    distance_metric=VectorDistances.COSINE
                ),
                properties=[
                    Property(name="table_name", data_type=DataType.TEXT),
                    Property(name="full_table_name", data_type=DataType.TEXT),
                    Property(name="dataset", data_type=DataType.TEXT),
                    Property(name="project", data_type=DataType.TEXT),
                    Property(name="columns", data_type=DataType.TEXT_ARRAY),
                    Property(name="column_types", data_type=DataType.TEXT_ARRAY),
                    Property(name="description", data_type=DataType.TEXT),
                    Property(name="sample_queries", data_type=DataType.TEXT_ARRAY),
                    Property(name="row_count", data_type=DataType.INT),
                    Property(name="size_bytes", data_type=DataType.INT),
                    Property(name="created_at", data_type=DataType.DATE),
                ]
            )
            print("✅ Created TableSchema collection in Weaviate")
            return True
        except Exception as e:
            print(f"❌ Error creating Weaviate schema: {e}")
            return False
    
    def get_table_metadata(self) -> List[Dict[str, Any]]:
        """Fetch metadata for all tables in the dataset"""
        tables_metadata = []
        
        # Get list of tables
        tables = self.bq_client.list_tables(f"{self.project}.{self.dataset}")
        
        for table in tables:
            table_ref = self.bq_client.get_table(table)
            
            # Get column information
            columns = []
            column_types = []
            for field in table_ref.schema:
                columns.append(field.name)
                column_types.append(field.field_type)
            
            # Create description based on table name and columns
            description = self._generate_table_description(table.table_id, columns)
            
            # Generate sample queries based on table structure
            sample_queries = self._generate_sample_queries(table.table_id, columns)
            
            metadata = {
                "table_name": table.table_id,
                "full_table_name": f"`{self.project}.{self.dataset}.{table.table_id}`",
                "dataset": self.dataset,
                "project": self.project,
                "columns": columns,
                "column_types": column_types,
                "description": description,
                "sample_queries": sample_queries,
                "row_count": table_ref.num_rows or 0,
                "size_bytes": table_ref.num_bytes or 0,
                "created_at": table_ref.created.isoformat() if table_ref.created else datetime.now().isoformat()
            }
            
            tables_metadata.append(metadata)
            print(f"📊 Fetched metadata for table: {table.table_id}")
        
        return tables_metadata
    
    def _generate_table_description(self, table_name: str, columns: List[str]) -> str:
        """Generate a description of the table based on its name and columns"""
        descriptions = {
            "ACDOCA": "Universal Journal Entry table containing financial accounting documents with details like company code, fiscal year, accounts, and amounts in various currencies",
            "ACDOCA_P2P": "Procure-to-Pay specific journal entries for tracking purchasing and payment transactions",
            "ACDOCA_PP": "Production Planning journal entries for manufacturing and production related financial postings",
            "AFIH": "Maintenance order header data including order types, equipment, and planning information",
            "AFKO": "Production order header with production quantities, materials, and scheduling data",
            "AFRU": "Order confirmations containing actual work performed, quantities produced, and time recordings",
            "ANOMALY_LOG": "System anomaly detection log for tracking unusual patterns and exceptions",
            "AUFK": "Order master data including maintenance, production, and internal orders with cost centers and WBS elements",
            "AUFK_PM": "Plant Maintenance specific order data for equipment maintenance and repairs",
            "BKPF": "Accounting document header with posting dates, document types, and reference information",
            "BKPF_P2P": "Procure-to-Pay accounting document headers for vendor invoices and payments",
            "BKPF_PP": "Production Planning accounting document headers for production related postings",
            "BSAD": "Cleared customer items showing settled accounts receivable transactions",
            "BSAK": "Cleared vendor items showing settled accounts payable transactions",
            "BSEG": "Accounting document line items with general ledger account details and amounts",
            "BSEG_P2P": "Procure-to-Pay accounting line items for purchasing documents",
            "BSEG_PP": "Production Planning accounting line items for production postings",
            "CAUFVD": "Production order detailed view combining header and operation data",
            "CEPC": "Profit center master data with hierarchy and organizational assignments",
            "COEP": "CO line items for controlling postings including cost centers and internal orders"
        }
        
        base_desc = descriptions.get(table_name, f"Table {table_name} containing business data")
        
        # Add column information to description
        col_info = f" Key columns include: {', '.join(columns[:10])}" if columns else ""
        
        return base_desc + col_info
    
    def _generate_sample_queries(self, table_name: str, columns: List[str]) -> List[str]:
        """Generate sample natural language queries for the table"""
        queries = []
        
        # Generic queries
        queries.append(f"Show me all data from {table_name}")
        queries.append(f"What is in the {table_name} table?")
        
        # Table-specific queries
        if "ACDOCA" in table_name:
            queries.extend([
                "Show me financial journal entries",
                "What are the accounting documents?",
                "Show me GL account postings",
                "Financial data by company code",
                "Journal entries by fiscal year"
            ])
        elif "AUFK" in table_name:
            queries.extend([
                "Show me all orders",
                "List production orders",
                "Orders by plant",
                "Order status report",
                "Orders by type"
            ])
        elif "BKPF" in table_name or "BSEG" in table_name:
            queries.extend([
                "Show accounting documents",
                "Document headers and line items",
                "Postings by date",
                "Financial documents by type"
            ])
        elif "AFKO" in table_name:
            queries.extend([
                "Production order details",
                "Manufacturing orders",
                "Production quantities"
            ])
        
        # Add column-based queries
        if "GJAHR" in columns:
            queries.append("Data by fiscal year")
        if "BUKRS" in columns or "RBUKRS" in columns:
            queries.append("Data by company code")
        if "WERKS" in columns:
            queries.append("Data by plant")
        if "HSL" in columns or "WSL" in columns:
            queries.append("Show amounts and values")
            
        return queries
    
    def create_embedding(self, text: str) -> List[float]:
        """Create embedding for a text string using OpenAI"""
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"❌ Error creating embedding: {e}")
            return []
    
    def store_table_embeddings(self, tables_metadata: List[Dict[str, Any]]):
        """Store table metadata and embeddings in Weaviate"""
        collection = self.weaviate_client.collections.get("TableSchema")
        
        for table_meta in tables_metadata:
            # Create text for embedding combining all relevant information
            embedding_text = f"""
            Table: {table_meta['table_name']}
            Description: {table_meta['description']}
            Columns: {', '.join(table_meta['columns'])}
            Sample queries: {' '.join(table_meta['sample_queries'])}
            """
            
            # Generate embedding
            embedding = self.create_embedding(embedding_text)
            
            if embedding:
                try:
                    # Store in Weaviate
                    collection.data.insert(
                        properties=table_meta,
                        vector=embedding
                    )
                    print(f"✅ Stored embeddings for table: {table_meta['table_name']}")
                except Exception as e:
                    print(f"❌ Error storing {table_meta['table_name']}: {e}")
            else:
                print(f"❌ Failed to create embedding for {table_meta['table_name']}")
    
    def verify_embeddings(self):
        """Verify that embeddings were created successfully"""
        collection = self.weaviate_client.collections.get("TableSchema")
        
        # Count total objects
        response = collection.aggregate.over_all(total_count=True)
        count = response.total_count
        
        print(f"\n📈 Total tables with embeddings: {count}")
        
        # Test a sample query
        if count > 0:
            test_query = "Show me financial data"
            test_embedding = self.create_embedding(test_query)
            
            results = collection.query.near_vector(
                near_vector=test_embedding,
                limit=3
            )
            
            print(f"\n🔍 Test search for '{test_query}':")
            for item in results.objects:
                print(f"  - {item.properties['table_name']}: {item.properties['description'][:100]}...")
    
    def run(self):
        """Main execution flow"""
        print("🚀 Starting BigQuery table embedding creation...")
        
        # Step 1: Create Weaviate schema
        if not self.create_weaviate_schema():
            return
        
        # Step 2: Get table metadata from BigQuery
        print("\n📊 Fetching table metadata from BigQuery...")
        tables_metadata = self.get_table_metadata()
        print(f"Found {len(tables_metadata)} tables")
        
        # Step 3: Create and store embeddings
        print("\n🧮 Creating and storing embeddings...")
        self.store_table_embeddings(tables_metadata)
        
        # Step 4: Verify
        print("\n✨ Verification:")
        self.verify_embeddings()
        
        # Cleanup
        self.weaviate_client.close()
        print("\n✅ Embedding creation completed!")

if __name__ == "__main__":
    creator = TableEmbeddingCreator()
    creator.run()