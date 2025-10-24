"""
Create comprehensive Excel file with all data needed for sequential clustering
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import pandas as pd
import numpy as np
from datetime import datetime
from data_collector import FreeDataCollector
from embedding_generator import EmbeddingGenerator

def create_comprehensive_excel():
    """Create Excel file with all columns needed for sequential clustering"""
    
    print("="*80)
    print("Creating Comprehensive Sequential Clustering Excel File")
    print("="*80)
    
    # Load raw issues
    print("\n1. Loading raw issues data...")
    collector = FreeDataCollector()
    all_issues = collector.load_documents()
    print(f"   ✓ Loaded {len(all_issues)} issues")
    
    # Load embeddings
    print("\n2. Loading embeddings...")
    generator = EmbeddingGenerator()
    issues, embeddings = generator.load_embeddings()
    print(f"   ✓ Loaded {len(embeddings)} embeddings (shape: {embeddings.shape})")
    
    # Create comprehensive dataset
    print("\n3. Building comprehensive dataset...")
    data = []
    
    for idx, issue in enumerate(issues):
        # Get embedding for this issue
        embedding = embeddings[idx]
        
        # Create full document content
        title = issue.get('title', '')
        body = issue.get('body', '')
        document_content = f"{title}\n\n{body}" if body else title
        
        # Convert embedding to string (first 100 dimensions for Excel display)
        embedding_preview = ','.join([f"{x:.6f}" for x in embedding[:100]])
        
        # Store full embedding as base64 encoded numpy array for actual clustering
        embedding_bytes = embedding.tobytes()
        embedding_hex = embedding_bytes.hex()
        
        row = {
            'id': issue.get('id', ''),
            'number': issue.get('number', ''),
            'status': issue.get('state', 'open'),
            'title': title,
            'created_date': issue.get('created_at', ''),
            'closed_date': issue.get('closed_at', '') or '',
            'updated_date': issue.get('updated_at', ''),
            'description': body[:500] if body else '',  # First 500 chars
            'document_content': document_content,
            'embedding_preview': embedding_preview,  # For display
            'embedding_full': embedding_hex,  # For actual clustering
            'embedding_dims': len(embedding),
            'labels': ','.join(issue.get('labels', [])),
            'author': issue.get('user', {}).get('login', '') if isinstance(issue.get('user'), dict) else '',
            'comments_count': issue.get('comments', 0),
            'url': issue.get('html_url', '')
        }
        
        data.append(row)
    
    # Create DataFrame
    df = pd.DataFrame(data)
    
    print(f"\n4. Created DataFrame with {len(df)} rows and {len(df.columns)} columns")
    print(f"   Columns: {list(df.columns)}")
    
    # Save to Excel
    output_path = os.path.join(os.path.dirname(__file__), 'sequential_clustering_data.xlsx')
    print(f"\n5. Saving to Excel: {output_path}")
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Main data sheet
        df.to_excel(writer, sheet_name='Issues_Data', index=False)
        
        # Create a summary sheet
        summary_data = {
            'Metric': [
                'Total Issues',
                'Open Issues',
                'Closed Issues',
                'Embedding Dimensions',
                'Date Range Start',
                'Date Range End',
                'Total Authors',
                'Average Comments per Issue'
            ],
            'Value': [
                len(df),
                len(df[df['status'] == 'open']),
                len(df[df['status'] == 'closed']),
                df['embedding_dims'].iloc[0],
                df['created_date'].min(),
                df['created_date'].max(),
                df['author'].nunique(),
                df['comments_count'].mean()
            ]
        }
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Create column descriptions sheet
        descriptions = {
            'Column': [
                'id', 'number', 'status', 'title', 'created_date', 'closed_date',
                'updated_date', 'description', 'document_content', 'embedding_preview',
                'embedding_full', 'embedding_dims', 'labels', 'author', 
                'comments_count', 'url'
            ],
            'Description': [
                'Unique identifier for the issue',
                'Issue number in the repository',
                'Current status (open/closed)',
                'Issue title',
                'Date when issue was created',
                'Date when issue was closed (if closed)',
                'Date when issue was last updated',
                'First 500 characters of issue description',
                'Full document content (title + description)',
                'Preview of first 100 embedding dimensions',
                'Full embedding encoded as hex string (for clustering)',
                'Number of dimensions in embedding (1024)',
                'Comma-separated list of labels',
                'GitHub username of issue author',
                'Number of comments on the issue',
                'GitHub URL to the issue'
            ]
        }
        desc_df = pd.DataFrame(descriptions)
        desc_df.to_excel(writer, sheet_name='Column_Descriptions', index=False)
    
    print(f"   ✓ Excel file created successfully!")
    print(f"\n6. File Statistics:")
    print(f"   - Size: {os.path.getsize(output_path) / (1024*1024):.2f} MB")
    print(f"   - Sheets: Issues_Data, Summary, Column_Descriptions")
    
    print("\n" + "="*80)
    print("Excel file ready for sequential clustering!")
    print("="*80)
    
    return output_path

if __name__ == '__main__':
    create_comprehensive_excel()
