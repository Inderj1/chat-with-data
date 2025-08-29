from typing import List, Dict, Optional, Any
from google.cloud import bigquery
from app.core.config import settings
import os

class BigQueryService:
    def __init__(self):
        # Only set GOOGLE_APPLICATION_CREDENTIALS if it's a valid file path
        if settings.GOOGLE_APPLICATION_CREDENTIALS and settings.GOOGLE_APPLICATION_CREDENTIALS != "path/to/service-account.json":
            if os.path.exists(settings.GOOGLE_APPLICATION_CREDENTIALS):
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS
        
        self.client = None
        self.project = settings.GOOGLE_CLOUD_PROJECT
        self.dataset = settings.BIGQUERY_DATASET
        
        if self.project:
            try:
                # This will use ADC if GOOGLE_APPLICATION_CREDENTIALS is not set
                self.client = bigquery.Client(project=self.project)
            except Exception as e:
                print(f"Failed to initialize BigQuery client: {e}")
    
    async def execute_query(
        self,
        query: str,
        dataset: Optional[str] = None,
        limit: Optional[int] = 1000
    ) -> List[Dict]:
        if not self.client:
            return []
        
        try:
            if limit and "LIMIT" not in query.upper():
                query = f"{query} LIMIT {limit}"
            
            query_job = self.client.query(query)
            results = query_job.result()
            
            rows = []
            for row in results:
                rows.append(dict(row))
            
            return rows
        except Exception as e:
            raise Exception(f"BigQuery error: {str(e)}")
    
    async def list_tables(self, dataset: Optional[str] = None) -> List[Dict]:
        if not self.client:
            return []
        
        dataset_id = dataset or self.dataset
        if not dataset_id:
            return []
        
        try:
            tables = self.client.list_tables(f"{self.project}.{dataset_id}")
            
            table_list = []
            for table in tables:
                table_ref = self.client.get_table(table.reference)
                table_list.append({
                    "name": table.table_id,
                    "dataset": dataset_id,
                    "row_count": table_ref.num_rows,
                    "created": str(table_ref.created),
                    "modified": str(table_ref.modified),
                    "schema": [
                        {
                            "name": field.name,
                            "type": field.field_type,
                            "mode": field.mode
                        }
                        for field in table_ref.schema
                    ]
                })
            
            return table_list
        except Exception as e:
            return []
    
    async def get_table_schema(self, table_name: str, dataset: Optional[str] = None) -> Dict:
        if not self.client:
            return {}
        
        dataset_id = dataset or self.dataset
        if not dataset_id:
            return {}
        
        try:
            table_ref = self.client.get_table(f"{self.project}.{dataset_id}.{table_name}")
            
            return {
                "name": table_name,
                "dataset": dataset_id,
                "columns": [
                    {
                        "name": field.name,
                        "type": field.field_type,
                        "mode": field.mode,
                        "description": field.description
                    }
                    for field in table_ref.schema
                ],
                "row_count": table_ref.num_rows,
                "size_bytes": table_ref.num_bytes,
                "created": str(table_ref.created),
                "modified": str(table_ref.modified)
            }
        except Exception as e:
            return {}