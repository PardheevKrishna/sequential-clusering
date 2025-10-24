"""
Interactive Dash UI with 2D Animated Clustering Visualization

Features:
- Smooth 2D scatter plot with animated transitions
- Month-by-month playback with interpolation
- Professional design with modern UI
- Cluster statistics panel
- Real-time animation controls
"""
import json
import numpy as np
import pandas as pd
from datetime import datetime
from typing import List, Dict
import dash
from dash import dcc, html, Input, Output, State, callback_context
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import plotly.express as px
from utils import Config, main_logger as app_logger


# Initialize Dash app with professional theme
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.SLATE],
    title="Sequential Clustering Animation"
)

# Global data storage
DATA_STORE = {
    'monthly_results': [],
    'current_month_idx': 0,
    'issues': [],
    'embeddings': None
}


def load_data():
    """Load all required data"""
    app_logger.info("Loading data for visualization...")
    
    try:
        from embedding_generator import EmbeddingGenerator
        from sequential_clustering import SequentialClusteringEngine
        from data_collector import FreeDataCollector
        
        # Load embeddings
        app_logger.info("Loading embeddings...")
        generator = EmbeddingGenerator()
        issues, embeddings = generator.load_embeddings()
        
        # Load documents
        app_logger.info("Loading documents...")
        collector = FreeDataCollector()
        all_issues = collector.load_documents()
        
        # Process clustering
        app_logger.info("Processing clustering...")
        engine = SequentialClusteringEngine()
        monthly_results = engine.process_sequential_clustering(all_issues, embeddings)
        
        DATA_STORE['monthly_results'] = monthly_results
        DATA_STORE['issues'] = issues
        DATA_STORE['embeddings'] = embeddings
        
        app_logger.info(f"Data loaded: {len(monthly_results)} months")
        return True
    
    except Exception as e:
        app_logger.error(f"Failed to load data: {e}")
        return False


def create_animated_figure(monthly_results: List[Dict], speed: int = 1200) -> go.Figure:
    """
    Create a figure with animation frames for all months
    Shows smooth transitions as clusters grow, shrink, merge, and split
    
    Args:
        monthly_results: List of all monthly results
        speed: Animation speed in milliseconds (default 1200)
        
    Returns:
        Plotly figure with animation frames
    """
    # Generate unique colors for each cluster ID across ALL months (consistent mapping)
    all_cluster_ids = set()
    for month_result in monthly_results:
        labels = month_result['cluster_labels']
        all_cluster_ids.update([label for label in labels if label != -1])
    
    # Sort cluster IDs to ensure consistent color assignment
    sorted_cluster_ids = sorted(list(all_cluster_ids))
    
    # Create FIXED color palette - each cluster_id gets the SAME color always
    color_palette = {}
    for i, cluster_id in enumerate(sorted_cluster_ids):
        # Use golden angle (137.5°) for maximum color differentiation
        hue = (i * 137.5) % 360
        color_palette[cluster_id] = f'hsl({hue}, 90%, 65%)'
    
    app_logger.info(f"Generated consistent color palette for {len(color_palette)} clusters")
    app_logger.info(f"Cluster ID range: {min(sorted_cluster_ids)} to {max(sorted_cluster_ids)}")
    
    # Build frames for each month
    frames = []
    slider_steps = []
    
    # Track global min/max for consistent scaling
    all_x = []
    all_y = []
    for month_result in monthly_results:
        reduced_emb = month_result['reduced_embeddings'][:, :2]
        all_x.extend(reduced_emb[:, 0])
        all_y.extend(reduced_emb[:, 1])
    
    x_range = [min(all_x) - 1, max(all_x) + 1]
    y_range = [min(all_y) - 1, max(all_y) + 1]
    
    app_logger.info(f"Visualization ranges: X=[{x_range[0]:.2f}, {x_range[1]:.2f}], Y=[{y_range[0]:.2f}, {y_range[1]:.2f}]")
    
    for month_idx, month_result in enumerate(monthly_results):
        reduced_emb = month_result['reduced_embeddings'][:, :2]
        labels = month_result['cluster_labels']
        issues = month_result['issues']
        
        # Prepare data for this month
        df = pd.DataFrame({
            'x': reduced_emb[:, 0],
            'y': reduced_emb[:, 1],
            'cluster': labels,
            'title': [issue['title'][:60] + '...' if len(issue['title']) > 60 else issue['title'] 
                      for issue in issues],
            'doc_id': [issue['id'] for issue in issues]
        })
        
        # Create traces for this frame
        frame_traces = []
        
        # Separate cluster and noise points
        cluster_df = df[df['cluster'] != -1].copy()
        noise_df = df[df['cluster'] == -1].copy()
        
        # Add ALL cluster points in ONE trace with individual colors
        if len(cluster_df) > 0:
            # Assign color to each point based on its cluster
            cluster_df['color'] = cluster_df['cluster'].apply(lambda c: color_palette[c])
            
            # Calculate cluster sizes for sizing
            cluster_sizes = cluster_df['cluster'].value_counts().to_dict()
            cluster_df['cluster_size'] = cluster_df['cluster'].map(cluster_sizes)
            
            # Dynamic marker size per point based on its cluster size
            cluster_df['marker_size'] = cluster_df['cluster_size'].apply(
                lambda size: min(12, max(6, 4 + np.log2(size + 1) * 2))
            )
            
            frame_traces.append(go.Scatter(
                x=cluster_df['x'],
                y=cluster_df['y'],
                mode='markers',
                name='Clusters',
                marker=dict(
                    size=cluster_df['marker_size'].tolist(),
                    color=cluster_df['color'].tolist(),  # Individual colors per point!
                    line=dict(width=0.5, color='rgba(255, 255, 255, 0.3)'),
                    opacity=0.8,
                    symbol='circle'
                ),
                text=cluster_df['title'].tolist(),
                customdata=list(zip(cluster_df['cluster'].tolist(), cluster_df['cluster_size'].tolist())),
                hovertemplate='<b>Cluster %{customdata[0]}</b><br>' +
                             '<b>%{text}</b><br>' +
                             'Cluster Size: %{customdata[1]} documents<br>' +
                             'Position: (%{x:.2f}, %{y:.2f})<extra></extra>',
                showlegend=False
            ))
        
        # Add noise points (smaller, gray)
        if len(noise_df) > 0:
            frame_traces.append(go.Scatter(
                x=noise_df['x'],
                y=noise_df['y'],
                mode='markers',
                name='Noise/Outliers',
                marker=dict(
                    size=4,
                    color='rgba(100, 100, 100, 0.2)',
                    line=dict(width=0),
                    symbol='circle'
                ),
                text=noise_df['title'],
                hovertemplate='<b>Noise/Outlier</b><br>%{text}<extra></extra>',
                showlegend=False
            ))
        
        # Create frame
        frames.append(go.Frame(
            data=frame_traces,
            name=str(month_idx),
            layout=go.Layout(
                title=dict(
                    text=f"<b style='font-size:24px'>{month_result['month']}</b><br>" +
                         f"<span style='font-size:14px; color:#95a5a6'>📊 {month_result['n_documents']} Documents | " +
                         f"🎯 {month_result['n_clusters']} Clusters | " +
                         f"⚪ {month_result['n_noise']} Noise ({month_result['n_noise']/month_result['n_documents']*100:.1f}%)</span>",
                    x=0.5,
                    xanchor='center'
                )
            )
        ))
        
        # Slider step - NO transition duration for instant switching
        slider_steps.append(dict(
            args=[[str(month_idx)],
                  dict(frame=dict(duration=0, redraw=True),
                       mode='immediate',
                       transition=dict(duration=0))],
            label=month_result['month'],
            method='animate'
        ))
    
    # Create initial figure with first month's data
    fig = go.Figure(
        data=frames[0].data if frames else [],
        frames=frames
    )
    
    # Professional layout
    fig.update_layout(
        title=dict(
            text=f"<b style='font-size:24px'>{monthly_results[0]['month']}</b><br>" +
                 f"<span style='font-size:14px; color:#95a5a6'>Documents: {monthly_results[0]['n_documents']} | " +
                 f"Clusters: {monthly_results[0]['n_clusters']} | " +
                 f"Noise: {monthly_results[0]['n_noise']} ({monthly_results[0]['n_noise']/monthly_results[0]['n_documents']*100:.1f}%)</span>",
            x=0.5,
            xanchor='center',
            font=dict(size=28, color='#ECF0F1', family='Arial Black'),
            y=0.95
        ),
        xaxis=dict(
            title='<b>UMAP Dimension 1</b>',
            showgrid=True,
            gridwidth=1,
            gridcolor='rgba(100, 100, 100, 0.2)',
            zeroline=True,
            zerolinewidth=2,
            zerolinecolor='rgba(255, 255, 255, 0.1)',
            showline=True,
            linewidth=2,
            linecolor='rgba(255, 255, 255, 0.2)',
            title_font=dict(size=12, color='#95a5a6'),
            range=x_range,  # Fixed range for auto-scaling
            fixedrange=False
        ),
        yaxis=dict(
            title='<b>UMAP Dimension 2</b>',
            showgrid=True,
            gridwidth=1,
            gridcolor='rgba(100, 100, 100, 0.2)',
            zeroline=True,
            zerolinewidth=2,
            zerolinecolor='rgba(255, 255, 255, 0.1)',
            showline=True,
            linewidth=2,
            linecolor='rgba(255, 255, 255, 0.2)',
            title_font=dict(size=12, color='#95a5a6'),
            range=y_range,  # Fixed range for auto-scaling
            fixedrange=False
        ),
        paper_bgcolor='#0a0a0a',
        plot_bgcolor='#000000',
        font=dict(color='#ECF0F1', family='Arial, sans-serif'),
        showlegend=False,
        height=650,
        margin=dict(l=80, r=30, t=120, b=20),
        hovermode='closest',
        hoverlabel=dict(
            bgcolor='rgba(20, 20, 20, 0.95)',
            font_size=11,
            font_family='Arial',
            bordercolor='rgba(255, 255, 255, 0.5)'
        ),
        # Update menu for Play/Pause with smooth transitions
        updatemenus=[dict(
            type='buttons',
            showactive=False,
            visible=False,  # Hidden - we use custom buttons in layout
            x=0.12,
            y=0.10,
            xanchor='left',
            yanchor='bottom',
            buttons=[
                dict(
                    label='▶ Play',
                    method='animate',
                    args=[None, dict(
                        frame=dict(duration=speed, redraw=True),
                        fromcurrent=True,
                        mode='immediate',
                        transition=dict(duration=speed, easing='cubic-in-out')
                    )]
                ),
                dict(
                    label='⏸ Pause',
                    method='animate',
                    args=[[None], dict(
                        frame=dict(duration=0, redraw=False),
                        mode='immediate',
                        transition=dict(duration=0)
                    )]
                )
            ]
        )],
        # Slider only (instant transitions for manual control)
        sliders=[dict(
            active=0,
            yanchor='bottom',
            y=0.01,
            xanchor='left',
            x=0.12,
            len=0.85,
            currentvalue=dict(
                prefix='<b>Month: </b>',
                visible=True,
                xanchor='center',
                font=dict(size=14, color='#3498db')
            ),
            steps=slider_steps,
            bgcolor='rgba(30, 30, 30, 0.6)',
            bordercolor='rgba(255, 255, 255, 0.2)',
            borderwidth=1,
            ticklen=5,
            tickcolor='rgba(255, 255, 255, 0.3)',
            font=dict(size=10, color='#95a5a6')
        )]
    )
    
    return fig


def create_statistics_panel(month_result: Dict) -> dbc.Card:
    """Create professional statistics panel for current month"""
    
    cluster_sizes = {}
    for label in month_result['cluster_labels']:
        if label != -1:
            cluster_sizes[label] = cluster_sizes.get(label, 0) + 1
    
    # Sort clusters by size
    sorted_clusters = sorted(cluster_sizes.items(), key=lambda x: x[1], reverse=True)
    
    # Key metrics
    noise_pct = month_result['n_noise']/month_result['n_documents']*100
    avg_cluster_size = sum(cluster_sizes.values()) / len(cluster_sizes) if cluster_sizes else 0
    
    # Create top clusters visualization
    cluster_info = []
    for i, (cluster_id, size) in enumerate(sorted_clusters[:8]):
        pct = size / month_result['n_documents'] * 100
        # Progress bar for visual representation
        cluster_info.append(
            html.Div([
                html.Div([
                    html.Span(f"C{cluster_id}", style={'fontWeight': 'bold', 'marginRight': '8px'}),
                    html.Span(f"{size} docs ({pct:.1f}%)", style={'fontSize': '12px', 'color': '#95a5a6'})
                ], style={'marginBottom': '4px'}),
                dbc.Progress(
                    value=pct,
                    style={'height': '8px', 'marginBottom': '8px'},
                    color='info' if i < 3 else 'secondary'
                )
            ], style={'marginBottom': '8px'})
        )
    
    stats_content = [
        # Header with month
        dbc.CardHeader([
            html.Div([
                html.H3(month_result['month'], className="mb-0", 
                       style={'color': '#3498db', 'fontWeight': 'bold'}),
                html.P("Cluster Analysis", className="mb-0 text-muted", style={'fontSize': '12px'})
            ])
        ], style={'background': 'linear-gradient(135deg, #1a1a1a 0%, #2c3e50 100%)', 
                  'border': 'none'}),
        
        # Key metrics
        dbc.CardBody([
            # Documents
            html.Div([
                html.Div([
                    html.I(className="bi bi-file-text", style={'fontSize': '24px', 'color': '#3498db'}),
                ], style={'display': 'inline-block', 'marginRight': '15px', 'verticalAlign': 'middle'}),
                html.Div([
                    html.H2(f"{month_result['n_documents']:,}", className="mb-0", 
                           style={'color': '#ecf0f1', 'fontWeight': 'bold'}),
                    html.P("Total Documents", className="mb-0 text-muted", style={'fontSize': '12px'})
                ], style={'display': 'inline-block', 'verticalAlign': 'middle'})
            ], style={'padding': '15px', 'background': '#2c3e50', 'borderRadius': '8px', 
                     'marginBottom': '15px', 'boxShadow': '0 2px 4px rgba(0,0,0,0.3)'}),
            
            # Clusters and Noise row
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.H3(str(month_result['n_clusters']), className="mb-0",
                               style={'color': '#2ecc71', 'fontWeight': 'bold'}),
                        html.P("Clusters", className="mb-0 text-muted", style={'fontSize': '11px'})
                    ], style={'padding': '12px', 'background': '#34495e', 'borderRadius': '8px',
                             'textAlign': 'center', 'boxShadow': '0 2px 4px rgba(0,0,0,0.3)'})
                ], width=6),
                dbc.Col([
                    html.Div([
                        html.H3(f"{noise_pct:.1f}%", className="mb-0",
                               style={'color': '#e74c3c', 'fontWeight': 'bold'}),
                        html.P("Noise", className="mb-0 text-muted", style={'fontSize': '11px'})
                    ], style={'padding': '12px', 'background': '#34495e', 'borderRadius': '8px',
                             'textAlign': 'center', 'boxShadow': '0 2px 4px rgba(0,0,0,0.3)'})
                ], width=6)
            ], className="mb-3"),
            
            # Average cluster size
            html.Div([
                html.Span("Avg Cluster Size: ", style={'color': '#95a5a6', 'fontSize': '13px'}),
                html.Span(f"{avg_cluster_size:.1f} docs", 
                         style={'color': '#f39c12', 'fontWeight': 'bold', 'fontSize': '13px'})
            ], style={'marginBottom': '15px'}),
            
            # Top clusters section
            html.Hr(style={'borderColor': '#34495e', 'margin': '15px 0'}),
            html.H5("🏆 Largest Clusters", style={'color': '#ecf0f1', 'marginBottom': '12px', 
                                                   'fontSize': '16px'}),
            html.Div(cluster_info, style={'maxHeight': '300px', 'overflowY': 'auto'})
        ])
    ]
    
    return dbc.Card(
        stats_content,
        style={
            'background': 'linear-gradient(180deg, #1a1a1a 0%, #2c3e50 100%)',
            'border': '1px solid rgba(255, 255, 255, 0.1)',
            'borderRadius': '12px',
            'boxShadow': '0 4px 6px rgba(0, 0, 0, 0.3)',
            'height': '100%'
        }
    )


# App layout with professional design and data table
app.layout = dbc.Container([
    # Professional Header
    dbc.Row([
        dbc.Col([
            html.H1("Sequential Clustering Dashboard", style={
                'textAlign': 'center',
                'color': '#ECF0F1',
                'fontWeight': 'bold',
                'marginTop': '20px',
                'marginBottom': '10px',
                'fontSize': '36px',
                'letterSpacing': '2px'
            }),
            html.P("Real-time Cluster Evolution Analysis", style={
                'textAlign': 'center',
                'color': '#95a5a6',
                'fontSize': '14px',
                'marginBottom': '20px'
            })
        ])
    ], className="mb-3"),
    
    # Main Row: Controls + Visualization
    dbc.Row([
        # Left: Animation Controls
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Animation Controls", className="mb-0", style={'color': '#ECF0F1', 'textAlign': 'center'}),
                              style={'background': '#2c3e50', 'borderRadius': '8px 8px 0 0'}),
                dbc.CardBody([
                    # Play/Pause Buttons
                    html.Div([
                        dbc.ButtonGroup([
                            dbc.Button("▶ Play", id="btn-play", color="success", size="lg", className="me-2", 
                                      style={'fontSize': '15px', 'fontWeight': 'bold', 'width': '110px'}),
                            dbc.Button("⏸ Pause", id="btn-pause", color="warning", size="lg",
                                      style={'fontSize': '15px', 'fontWeight': 'bold', 'width': '110px'})
                        ], size="lg", style={'width': '100%', 'marginBottom': '20px'})
                    ]),
                    
                    html.Hr(style={'borderColor': 'rgba(255,255,255,0.1)', 'margin': '15px 0'}),
                    
                    # Speed Control
                    html.Div([
                        html.Label([
                            "Speed: ",
                            html.Span(id="speed-display", style={'color': '#3498db', 'fontWeight': 'bold'})
                        ], style={'color': '#ECF0F1', 'fontSize': '13px', 'marginBottom': '10px', 'display': 'block'}),
                        dcc.Slider(
                            id='speed-slider',
                            min=500,
                            max=3000,
                            step=250,
                            value=1200,
                            marks={
                                500: {'label': 'Fast', 'style': {'color': '#2ecc71', 'fontSize': '10px'}},
                                1200: {'label': 'Normal', 'style': {'color': '#3498db', 'fontSize': '10px'}},
                                2000: {'label': 'Slow', 'style': {'color': '#e67e22', 'fontSize': '10px'}},
                                3000: {'label': 'V.Slow', 'style': {'color': '#95a5a6', 'fontSize': '10px'}}
                            },
                            tooltip={"placement": "bottom", "always_visible": False}
                        )
                    ], style={'marginBottom': '15px'}),
                    
                    html.Hr(style={'borderColor': 'rgba(255,255,255,0.1)', 'margin': '15px 0'}),
                    
                    # Status Display
                    html.Div(id='playback-status', style={
                        'textAlign': 'center',
                        'padding': '12px',
                        'backgroundColor': 'rgba(52, 152, 219, 0.15)',
                        'borderRadius': '6px',
                        'border': '1px solid rgba(52, 152, 219, 0.4)',
                        'fontSize': '13px',
                        'fontWeight': 'bold'
                    })
                ], style={'padding': '20px'})
            ], style={
                'background': '#1a1a1a',
                'border': '1px solid rgba(52, 152, 219, 0.3)',
                'borderRadius': '10px',
                'boxShadow': '0 4px 8px rgba(52, 152, 219, 0.2)',
                'height': '100%'
            })
        ], width=12, lg=3, className="mb-4 mb-lg-0"),
        
        # Right: Main Visualization
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    dcc.Loading(
                        id="loading-plot",
                        type="circle",
                        color="#3498db",
                        children=[
                            dcc.Graph(
                                id='cluster-plot',
                                config={
                                    'displayModeBar': True,
                                    'displaylogo': False,
                                    'modeBarButtonsToRemove': ['select2d', 'lasso2d'],
                                    'toImageButtonOptions': {
                                        'format': 'png',
                                        'filename': 'sequential_clusters',
                                        'height': 1200,
                                        'width': 1920,
                                        'scale': 2
                                    }
                                },
                                style={'borderRadius': '8px'}
                            )
                        ]
                    )
                ], style={'padding': '15px'})
            ], style={
                'background': '#1a1a1a',
                'border': '1px solid rgba(255, 255, 255, 0.15)',
                'borderRadius': '10px',
                'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.4)'
            })
        ], width=12, lg=9)
    ], className="mb-4"),
    
    # Data Table Section
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Cluster Statistics Table", className="mb-0", style={'color': '#ECF0F1'}),
                              style={'background': '#2c3e50', 'borderRadius': '8px 8px 0 0'}),
                dbc.CardBody([
                    html.Div(id='data-table-container', style={'overflowX': 'auto'})
                ], style={'padding': '20px'})
            ], style={
                'background': '#1a1a1a',
                'border': '1px solid rgba(255, 255, 255, 0.15)',
                'borderRadius': '10px',
                'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.4)'
            })
        ], width=12)
    ], className="mb-4"),
    
    # Footer
    dbc.Row([
        dbc.Col([
            html.Div([
                html.P("UMAP + HDBSCAN + BGE-Large-EN | 10,000 Documents | 24 Months",
                    style={'textAlign': 'center', 'color': '#7f8c8d', 'fontSize': '12px', 'margin': '20px 0'})
            ])
        ])
    ])
    
], fluid=True, style={'background': '#0d0d0d', 'minHeight': '100vh', 'padding': '20px'})


# Animation state store
animation_state = {'playing': False, 'speed': 1200}


@app.callback(
    Output('speed-display', 'children'),
    Input('speed-slider', 'value')
)
def update_speed_display(speed):
    """Update speed display text with emojis"""
    animation_state['speed'] = speed
    if speed <= 750:
        return f"{speed}ms 🐇💨 (Very Fast)"
    elif speed <= 1000:
        return f"{speed}ms 🏃 (Fast)"
    elif speed <= 1500:
        return f"{speed}ms ⚙️ (Normal)"
    elif speed <= 2200:
        return f"{speed}ms 🐢 (Slow)"
    else:
        return f"{speed}ms 🐌 (Very Slow)"


@app.callback(
    Output('playback-status', 'children'),
    [Input('btn-play', 'n_clicks'),
     Input('btn-pause', 'n_clicks')],
    prevent_initial_call=True
)
def update_playback_status(play_clicks, pause_clicks):
    """Update playback status message"""
    ctx = callback_context
    if not ctx.triggered:
        return html.Div([
            "ℹ️ Ready to animate"
        ], style={'color': '#3498db'})
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    if button_id == 'btn-play':
        animation_state['playing'] = True
        return html.Div([
            "▶️ Animation Playing - Watch clusters evolve!"
        ], style={'color': '#2ecc71'})
    else:
        animation_state['playing'] = False
        return html.Div([
            "⏸️ Animation Paused - Click Play to resume"
        ], style={'color': '#f39c12'})


# Callback to update figure based on speed changes
@app.callback(
    Output('cluster-plot', 'figure'),
    [Input('btn-play', 'n_clicks'),
     Input('btn-pause', 'n_clicks'),
     Input('speed-slider', 'value')],
    prevent_initial_call=False
)
def update_animation(play_clicks, pause_clicks, speed):
    """Update animation figure with new speed setting"""
    if not DATA_STORE['monthly_results']:
        empty_fig = go.Figure()
        empty_fig.update_layout(
            paper_bgcolor='#0a0a0a',
            plot_bgcolor='#000000',
            font=dict(color='#ECF0F1'),
            title='Loading data...'
        )
        return empty_fig
    
    # Create animated figure with current speed
    fig = create_animated_figure(DATA_STORE['monthly_results'], speed=speed)
    return fig


# Callback to populate data table
@app.callback(
    Output('data-table-container', 'children'),
    Input('cluster-plot', 'figure')
)
def update_data_table(figure):
    """Generate Excel-like data table with cluster statistics for all months"""
    if not DATA_STORE['monthly_results']:
        return html.Div("Loading data...", style={'color': '#95a5a6', 'textAlign': 'center'})
    
    # Build table data
    table_data = []
    for month_result in DATA_STORE['monthly_results']:
        # Calculate cluster statistics
        cluster_sizes = {}
        for label in month_result['cluster_labels']:
            if label != -1:
                cluster_sizes[label] = cluster_sizes.get(label, 0) + 1
        
        # Get top 3 clusters
        sorted_clusters = sorted(cluster_sizes.items(), key=lambda x: x[1], reverse=True)
        top_3 = [f"C{cid} ({size})" for cid, size in sorted_clusters[:3]] if sorted_clusters else []
        top_3_str = ", ".join(top_3) if top_3 else "None"
        
        # Calculate metrics
        n_clusters = len(cluster_sizes)
        n_noise = month_result['n_noise']
        noise_pct = (n_noise / month_result['n_documents'] * 100) if month_result['n_documents'] > 0 else 0
        avg_size = sum(cluster_sizes.values()) / n_clusters if n_clusters > 0 else 0
        
        table_data.append({
            'Month': month_result['month'],
            'Total Docs': month_result['n_documents'],
            'Clusters': n_clusters,
            'Noise': f"{n_noise} ({noise_pct:.1f}%)",
            'Avg Size': f"{avg_size:.1f}",
            'Top 3 Clusters': top_3_str
        })
    
    # Create HTML table
    table_html = html.Table([
        # Header
        html.Thead(
            html.Tr([
                html.Th("Month", style={'padding': '12px', 'textAlign': 'left', 'borderBottom': '2px solid #3498db', 'color': '#3498db', 'fontWeight': 'bold'}),
                html.Th("Total Docs", style={'padding': '12px', 'textAlign': 'center', 'borderBottom': '2px solid #3498db', 'color': '#3498db', 'fontWeight': 'bold'}),
                html.Th("Clusters", style={'padding': '12px', 'textAlign': 'center', 'borderBottom': '2px solid #3498db', 'color': '#3498db', 'fontWeight': 'bold'}),
                html.Th("Noise", style={'padding': '12px', 'textAlign': 'center', 'borderBottom': '2px solid #3498db', 'color': '#3498db', 'fontWeight': 'bold'}),
                html.Th("Avg Cluster Size", style={'padding': '12px', 'textAlign': 'center', 'borderBottom': '2px solid #3498db', 'color': '#3498db', 'fontWeight': 'bold'}),
                html.Th("Top 3 Clusters (by size)", style={'padding': '12px', 'textAlign': 'left', 'borderBottom': '2px solid #3498db', 'color': '#3498db', 'fontWeight': 'bold'})
            ], style={'background': '#1a1a1a'})
        ),
        # Body
        html.Tbody([
            html.Tr([
                html.Td(row['Month'], style={'padding': '10px 12px', 'borderBottom': '1px solid rgba(255,255,255,0.1)', 'color': '#ECF0F1', 'fontWeight': 'bold'}),
                html.Td(row['Total Docs'], style={'padding': '10px 12px', 'borderBottom': '1px solid rgba(255,255,255,0.1)', 'textAlign': 'center', 'color': '#ECF0F1'}),
                html.Td(row['Clusters'], style={'padding': '10px 12px', 'borderBottom': '1px solid rgba(255,255,255,0.1)', 'textAlign': 'center', 'color': '#2ecc71', 'fontWeight': 'bold'}),
                html.Td(row['Noise'], style={'padding': '10px 12px', 'borderBottom': '1px solid rgba(255,255,255,0.1)', 'textAlign': 'center', 'color': '#e74c3c'}),
                html.Td(row['Avg Size'], style={'padding': '10px 12px', 'borderBottom': '1px solid rgba(255,255,255,0.1)', 'textAlign': 'center', 'color': '#f39c12'}),
                html.Td(row['Top 3 Clusters'], style={'padding': '10px 12px', 'borderBottom': '1px solid rgba(255,255,255,0.1)', 'color': '#95a5a6', 'fontSize': '12px'})
            ], style={
                'background': '#0d0d0d' if i % 2 == 0 else '#1a1a1a',
                'transition': 'background 0.2s'
            }) for i, row in enumerate(table_data)
        ])
    ], style={
        'width': '100%',
        'borderCollapse': 'collapse',
        'fontSize': '13px',
        'fontFamily': 'Arial, sans-serif',
        'boxShadow': '0 2px 4px rgba(0,0,0,0.3)'
    })
    
    return table_html


def main():
    """Main execution function"""
    app_logger.info("="*80)
    app_logger.info("Starting Sequential Clustering Visualization Dashboard")
    app_logger.info("="*80)
    
    # Load data
    if not load_data():
        app_logger.error("Failed to load data. Please run data collection, embedding, and clustering first.")
        return
    
    app_logger.info(f"Loaded {len(DATA_STORE['monthly_results'])} months of data")
    app_logger.info(f"Starting server on http://{Config.DASH_HOST}:{Config.DASH_PORT}")
    
    # Run app
    app.run(
        host=Config.DASH_HOST,
        port=Config.DASH_PORT,
        debug=Config.DASH_DEBUG
    )


if __name__ == '__main__':
    main()
