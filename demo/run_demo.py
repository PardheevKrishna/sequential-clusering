"""
Sequential Clustering Visualization - Demo Script

This script loads data from Excel file and runs sequential clustering
to create an interactive dashboard.

Usage:
    python run_demo.py

Requirements:
    - Excel file: sequential_clustering_data.xlsx (in demo folder)
    - Virtual environment activated
    - All dependencies installed
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

def load_data_from_excel():
    """Load and process data from Excel file"""
    excel_path = os.path.join(os.path.dirname(__file__), 'sequential_clustering_data.xlsx')
    
    if not os.path.exists(excel_path):
        print(f"ERROR: Excel file not found: {excel_path}")
        print("Please run: python demo/create_excel.py first")
        sys.exit(1)
    
    print(f"Loading data from Excel: {excel_path}")
    
    # Read Excel file
    df = pd.read_excel(excel_path, sheet_name='Issues_Data')
    print(f"✓ Loaded {len(df)} issues from Excel")
    
    # Parse embeddings from hex string
    print("✓ Parsing embeddings...")
    embeddings = []
    for hex_str in df['embedding_full']:
        # Convert hex string back to bytes
        embedding_bytes = bytes.fromhex(hex_str)
        # Convert bytes to numpy array
        embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
        embeddings.append(embedding)
    
    embeddings = np.array(embeddings)
    print(f"✓ Parsed embeddings with shape: {embeddings.shape}")
    
    # Create issues list
    issues = []
    for _, row in df.iterrows():
        issue = {
            'id': row['id'],
            'number': row['number'],
            'state': row['status'],
            'title': row['title'],
            'body': row['description'],
            'created_at': row['created_date'],
            'closed_at': row['closed_date'] if pd.notna(row['closed_date']) else None,
            'updated_at': row['updated_date'],
            'labels': row['labels'].split(',') if row['labels'] else [],
            'user': {'login': row['author']},
            'comments': row['comments_count'],
            'html_url': row['url']
        }
        issues.append(issue)
    
    return issues, embeddings

def run_clustering_and_visualization(issues, embeddings):
    """Run sequential clustering and start dashboard"""
    from sequential_clustering import SequentialClusteringEngine
    import dash
    from dash import dcc, html, Input, Output, callback_context
    import dash_bootstrap_components as dbc
    import plotly.graph_objects as go
    from utils import Config
    
    print("\nProcessing sequential clustering...")
    engine = SequentialClusteringEngine()
    monthly_results = engine.process_sequential_clustering(issues, embeddings)
    
    print(f"✓ Clustering complete: {len(monthly_results)} months processed")
    
    # Import and modify app to use our data
    from app import create_animated_figure, app, DATA_STORE
    
    # Store data
    DATA_STORE['monthly_results'] = monthly_results
    DATA_STORE['issues'] = issues
    DATA_STORE['embeddings'] = embeddings
    
    print(f"\n{'='*80}")
    print("Dashboard ready! Open your browser to: http://0.0.0.0:8050")
    print(f"{'='*80}\n")
    
    # Run server
    app.run(
        host=Config.DASH_HOST,
        port=Config.DASH_PORT,
        debug=Config.DASH_DEBUG
    )

if __name__ == '__main__':
    print("="*80)
    print("SEQUENTIAL CLUSTERING VISUALIZATION - DEMO")
    print("="*80)
    print()
    print("This demo uses ONLY the Excel file for clustering!")
    print()
    print("Features:")
    print("  ✓ Load data from sequential_clustering_data.xlsx")
    print("  ✓ Perform clustering on-the-fly")
    print("  ✓ Interactive 2D cluster visualization")
    print("  ✓ Month-by-month animation")
    print("  ✓ Play/Pause controls")
    print("  ✓ Speed adjustment")
    print()
    print("Press Ctrl+C to stop the server")
    print("="*80)
    print()
    
    try:
        # Load data from Excel
        issues, embeddings = load_data_from_excel()
        
        # Run clustering and visualization
        run_clustering_and_visualization(issues, embeddings)
        
    except KeyboardInterrupt:
        print("\n\nShutting down gracefully...")
        print("Thank you for using Sequential Clustering Visualization!")
    except Exception as e:
        print(f"\n\nERROR: {e}")
        import traceback
        traceback.print_exc()
