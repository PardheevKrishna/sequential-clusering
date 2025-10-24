# Sequential Clustering Visualization - Demo Guide

## 📋 Table of Contents
1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Understanding the Approach](#understanding-the-approach)
4. [Excel File Explanation](#excel-file-explanation)
5. [Dashboard Features](#dashboard-features)
6. [Technical Architecture](#technical-architecture)
7. [Interpretation Guide](#interpretation-guide)

---

## 🎯 Overview

This project implements **Sequential Clustering Analysis** to track how document clusters evolve over time. By analyzing 10,000 GitHub issues across 24 months (January 2023 - December 2024), we can visualize patterns, trends, and cluster dynamics in textual data.

### What Problem Does This Solve?

Traditional clustering provides a single snapshot in time. This approach answers questions like:
- How do topics/themes evolve month-by-month?
- Which clusters grow, shrink, merge, or split over time?
- Are new themes emerging or old ones disappearing?
- What are the temporal patterns in document similarity?

---

## 🚀 Quick Start

### Prerequisites
```powershell
# 1. Make sure Python virtual environment is activated
.\venv\Scripts\Activate.ps1

# 2. Ensure all dependencies are installed
pip install -r requirements.txt

# 3. Create the comprehensive Excel file (first time only)
python demo/create_excel.py
```

### Running the Demo
```powershell
# From the demo folder
cd demo
python run_demo.py

# OR from the project root
python demo/run_demo.py
```

**Note:** The demo uses **ONLY** the Excel file (`sequential_clustering_data.xlsx`) and performs clustering on-the-fly!

### Accessing the Dashboard
1. Wait for "Dashboard ready! Open your browser to: http://0.0.0.0:8050" message
2. Open your web browser
3. Navigate to: **http://localhost:8050** or **http://0.0.0.0:8050**
4. The interactive dashboard will load with animation controls

---

## 🧠 Understanding the Approach

### Step-by-Step Methodology

#### 1. **Data Collection** (`data_collector.py`)
```
Goal: Gather 10,000 GitHub issues from microsoft/vscode repository

Process:
├── Fetch issues via GitHub API
├── Filter for specific date range (Jan 2023 - Dec 2024)
├── Extract: Title, Body, Created Date, State
├── Save to: data/raw/github_issues.json
└── Result: 10,000 documents with temporal metadata
```

**Why GitHub Issues?**
- Rich textual content (titles + descriptions)
- Natural temporal evolution
- Real-world data with clear semantics
- Public and reproducible

#### 2. **Semantic Embedding** (`embedding_generator.py`)
```
Goal: Convert text to numerical vectors capturing semantic meaning

Model: BAAI/bge-large-en-v1.5
├── Type: Sentence Transformer
├── Dimensions: 1024-dimensional vectors
├── Training: Trained on massive text corpus
└── Advantage: Captures semantic similarity better than TF-IDF

Process:
├── Load 10,000 issue documents
├── Concatenate title + body
├── Generate embeddings using BGE model (GPU-accelerated)
├── Save to: data/processed/embeddings.npz
└── Output: 10,000 × 1024 numerical matrix
```

**Why BGE (BAAI General Embedding)?**
- State-of-the-art performance on semantic search tasks
- Better than OpenAI embeddings for similarity tasks
- Runs locally (no API costs)
- Optimized for retrieval and clustering

#### 3. **Dimensionality Reduction** (`sequential_clustering.py`)
```
Goal: Reduce 1024 dimensions to 2D for visualization

Algorithm: UMAP (Uniform Manifold Approximation and Projection)

Parameters:
├── n_components: 2 (for 2D visualization)
├── n_neighbors: 15 (local structure preservation)
├── min_dist: 0.1 (minimum distance between points)
├── metric: 'cosine' (best for text embeddings)
└── random_state: 42 (reproducibility)

Why UMAP over PCA or t-SNE?
├── Preserves both local AND global structure
├── Faster than t-SNE for large datasets
├── Better for clustering tasks
├── Captures non-linear patterns
└── Scales well to large datasets
```

**Technical Deep Dive:**
- **UMAP** constructs a high-dimensional graph of nearest neighbors
- Uses manifold learning to project to 2D while preserving distances
- Cosine similarity: Measures angle between vectors (ideal for text)
- Result: Each document becomes a point (x, y) in 2D space

#### 4. **Sequential Clustering** (`sequential_clustering.py`)
```
Goal: Cluster documents separately for each month

Algorithm: HDBSCAN (Hierarchical Density-Based Spatial Clustering)

Parameters:
├── min_cluster_size: 15 (minimum documents per cluster)
├── min_samples: 5 (minimum neighborhood density)
├── cluster_selection_method: 'eom' (Excess of Mass)
├── metric: 'euclidean' (for 2D UMAP coordinates)
└── prediction_data: True (for outlier detection)

Why HDBSCAN over K-Means or DBSCAN?
├── NO need to specify number of clusters
├── Automatically detects cluster count
├── Handles noise/outliers (-1 label)
├── Finds clusters of varying densities
├── Hierarchical: Can analyze at multiple scales
└── Robust to parameter choices

Monthly Processing:
FOR each month (24 total):
    1. Filter issues open in that month
    2. Get their 2D UMAP coordinates
    3. Run HDBSCAN clustering
    4. Label: C0, C1, C2, ..., CN, -1 (noise)
    5. Calculate statistics
    └── Store results

Output per Month:
├── cluster_labels: [0, 1, 1, -1, 2, ...]
├── reduced_embeddings: [(x1,y1), (x2,y2), ...]
├── n_clusters: 150-180 typically
├── n_noise: 200-400 outliers
└── n_documents: 3000-7600 issues
```

**Why Month-by-Month Instead of Global?**
- Captures temporal evolution (clusters change over time)
- New themes emerge, old ones fade
- Documents can shift between clusters
- More accurate than fitting one static model

#### 5. **Cluster ID Assignment** (APPROACH DECISION)
```
Two Possible Approaches:

Option A: Independent Cluster IDs (CHOSEN)
├── Each month: Fresh clustering from scratch
├── Cluster 0 in Jan ≠ Cluster 0 in Feb
├── IDs are month-specific only
├── Simpler implementation
├── Allows complete cluster reorganization
└── Color palette regenerated each month

Option B: Persistent Cluster IDs (NOT USED)
├── Track clusters across months via centroids
├── Match similar clusters using distance threshold
├── Cluster 0 in Jan = Cluster 0 in Feb (if similar)
├── Complex: Needs centroid matching logic
├── Issue: Cluster merging/splitting breaks tracking
└── Only useful if colors MUST be consistent

Current Implementation: Option A
├── Each month gets independent cluster IDs
├── Cluster IDs are sequential: 0, 1, 2, ..., N
├── Color palette: Fixed mapping using golden angle
├── Golden angle: (i * 137.5°) % 360 for max differentiation
└── Colors vary month-to-month (by design)
```

**Why Independent Cluster IDs?**
- Clustering is inherently unstable month-to-month
- New issues join, old issues close → different density structure
- HDBSCAN may find different optimal cluster counts (150-184)
- Forcing persistent IDs would compromise clustering quality
- Evolution is more important than color consistency

#### 6. **Visualization** (`app.py`)
```
Goal: Interactive animated dashboard with smooth transitions

Framework: Plotly Dash
├── Backend: Flask-based web server
├── Frontend: React.js components
├── Plotting: Plotly.js (WebGL-accelerated)
└── Styling: Bootstrap (dark theme)

Animation Architecture:
├── Create 24 frames (one per month)
├── Each frame: Scatter plot of all documents
├── Smooth transitions using Plotly animation API
├── Slider: Manual month selection (instant)
└── Play button: Auto-advance through months

Visual Encoding:
├── X-axis: UMAP dimension 1
├── Y-axis: UMAP dimension 2
├── Color: Cluster ID (HSL color space)
├── Size: Dynamic (4-12px based on log cluster size)
├── Opacity: 0.8 (to see overlapping points)
└── Gray points: Noise/outliers (-1 label)

Interaction Features:
├── Hover: Show issue title, cluster info
├── Zoom/Pan: Explore dense regions
├── Speed control: 500ms - 3000ms per frame
├── Play/Pause: Control animation
└── Statistics panel: Real-time cluster metrics
```

---

## 📊 Excel File Explanation

### File: `sequential_clustering_data.xlsx`

This comprehensive Excel file contains **ALL** the data needed for sequential clustering, with three sheets:

#### Sheet 1: Issues_Data (Main Data)

| Column | Description | Example | Data Type |
|--------|-------------|---------|-----------|
| **id** | Unique GitHub issue ID | `1234567890` | Integer |
| **number** | Issue number in repository | `12345` | Integer |
| **status** | Current status | `open` / `closed` | String |
| **title** | Issue title | `Add dark mode support` | String |
| **created_date** | When issue was created | `2023-01-15T10:30:00Z` | DateTime |
| **closed_date** | When issue was closed (if applicable) | `2023-02-20T14:15:00Z` | DateTime |
| **updated_date** | Last update timestamp | `2023-03-01T09:00:00Z` | DateTime |
| **description** | First 500 chars of issue body | `This feature would...` | String |
| **document_content** | Full text (title + description) | Full content for clustering | Text |
| **embedding_preview** | First 100 dimensions of embedding | `0.123456,-0.234567,...` | String |
| **embedding_full** | Complete 1024D embedding (hex encoded) | `3f8d4e90...` (hex string) | String |
| **embedding_dims** | Number of embedding dimensions | `1024` | Integer |
| **labels** | Comma-separated GitHub labels | `bug,enhancement` | String |
| **author** | GitHub username | `username123` | String |
| **comments_count** | Number of comments | `5` | Integer |
| **url** | GitHub URL to issue | `https://github.com/...` | String |

#### Sheet 2: Summary (Statistics)

Contains overview metrics:
- Total Issues
- Open/Closed counts
- Embedding dimensions
- Date range
- Author statistics
- Average comments

#### Sheet 3: Column_Descriptions

Detailed explanation of each column for reference.

#### Key Features of This Excel File

1. **Complete Dataset**: All 10,000 issues with full information
2. **Embeddings Included**: 1024-dimensional semantic vectors (hex encoded)
3. **Ready for Clustering**: Can be loaded and clustered without external dependencies
4. **Human-Readable**: Open in Excel to explore the data
5. **Reproducible**: Same data every time, no API calls needed

#### How the Demo Uses This Excel

```python
# 1. Load Excel file
df = pd.read_excel('sequential_clustering_data.xlsx')

# 2. Parse embeddings from hex strings
embeddings = [np.frombuffer(bytes.fromhex(hex_str)) for hex_str in df['embedding_full']]

# 3. Filter by date for each month
monthly_issues = df[df['created_date'].between(month_start, month_end)]

# 4. Run UMAP + HDBSCAN clustering
clusters = perform_clustering(monthly_embeddings)

# 5. Visualize in dashboard
display_interactive_plot(clusters)
```

---

## 🎛️ Dashboard Features

### Control Panel

#### 1. **Play/Pause Buttons**
- **Play (▶)**: Auto-advance through months sequentially
- **Pause (⏸)**: Stop animation at current month
- Use Case: Watch clusters evolve automatically

#### 2. **Speed Slider**
- **Range**: 500ms (Fast) to 3000ms (Very Slow)
- **Default**: 1200ms (Normal)
- **Purpose**: Control animation frame rate
- Tip: Use slow speed (2000ms+) to observe subtle changes

#### 3. **Month Slider**
- **Position**: Bottom of visualization
- **Function**: Manual month selection
- **Behavior**: Instant transition (no animation)
- Use Case: Jump to specific months for comparison

### Visualization Panel

#### Main Scatter Plot
```
Each Point Represents:
├── One GitHub issue document
├── Position: Semantic similarity (close = similar content)
├── Color: Cluster membership
└── Size: Logarithmically scaled by cluster size

Reading the Plot:
├── Dense regions: Strong thematic clusters
├── Scattered points: Diverse/unique content
├── Gray dots: Outliers (noise)
├── Large clusters: Dominant themes
└── Small clusters: Niche topics
```

#### Hover Information
When you hover over a point:
```
Cluster: 42
Issue Title: "Add support for..."
Cluster Size: 87 documents
Position: (3.45, -2.11)
```

#### Plot Controls (Toolbar)
- **📷 Camera**: Save as PNG (high resolution)
- **🔍 Zoom**: Box zoom / Zoom in/out
- **✋ Pan**: Move viewport
- **🏠 Home**: Reset to original view
- **🔄 Autoscale**: Fit all points in view

### Statistics Table

Located below the visualization, showing:

| Metric | What It Shows |
|--------|---------------|
| **Total Docs** | Number of issues in that month |
| **Clusters** | Count of identified thematic groups |
| **Noise** | Outliers (issues that don't fit clusters) |
| **Avg Size** | Typical cluster size (documents per cluster) |
| **Top 3 Clusters** | Largest clusters by document count |

---

## 🏗️ Technical Architecture

### System Components

```
┌─────────────────────────────────────────────────────────┐
│                   USER INTERFACE                        │
│  Web Browser → http://localhost:8050                    │
│  (Interactive Dashboard with Animation)                 │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│                   DASH WEB SERVER                       │
│  Framework: Plotly Dash (Flask + React)                │
│  Port: 8050                                             │
│  Handles: Routing, callbacks, data streaming           │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│                 VISUALIZATION ENGINE                    │
│  app.py                                                 │
│  ├── Load clustered data                               │
│  ├── Generate color palette (golden angle HSL)         │
│  ├── Create 24 animation frames                        │
│  ├── Configure Plotly figure with transitions          │
│  └── Render interactive scatter plot                   │
└─────────────────────────────────────────────────────────┘
                           ↑
┌─────────────────────────────────────────────────────────┐
│              CLUSTERING PIPELINE                        │
│  sequential_clustering.py                               │
│  ├── Month-by-month processing                         │
│  ├── UMAP dimensionality reduction (1024D → 2D)        │
│  ├── HDBSCAN density-based clustering                  │
│  ├── Statistical calculation                           │
│  └── Output: Cluster labels + coordinates              │
└─────────────────────────────────────────────────────────┘
                           ↑
┌─────────────────────────────────────────────────────────┐
│                EMBEDDING GENERATION                     │
│  embedding_generator.py                                 │
│  ├── Load raw text documents                           │
│  ├── BGE-Large model (1024-dimensional embeddings)     │
│  ├── GPU-accelerated inference (CUDA)                  │
│  ├── Batch processing (32 docs/batch)                  │
│  └── Output: Dense vectors capturing semantics         │
└─────────────────────────────────────────────────────────┘
                           ↑
┌─────────────────────────────────────────────────────────┐
│                   DATA COLLECTION                       │
│  data_collector.py                                      │
│  ├── GitHub API integration                            │
│  ├── Fetch 10,000 issues (2023-2024)                   │
│  ├── Extract title, body, metadata                     │
│  └── Save JSON with temporal information               │
└─────────────────────────────────────────────────────────┘
                           ↑
┌─────────────────────────────────────────────────────────┐
│                    DATA SOURCE                          │
│  GitHub: microsoft/vscode repository                    │
│  Issues API: https://api.github.com/repos/...          │
└─────────────────────────────────────────────────────────┘
```

### Data Flow

```
Raw Text         →  Embeddings      →  2D Coords      →  Cluster Labels  →  Visualization
─────────────────────────────────────────────────────────────────────────────────────────
"Add support     →  [0.234, -0.12,  →  (x: 3.45,     →  Cluster: 42     →  🔵 Blue dot
 for dark mode"  →   0.891, ...]    →   y: -2.11)    →  Size: 87 docs  →  at (3.45,-2.11)

(Title + Body)      1024 dimensions    2 dimensions     Group ID           Interactive plot
10,000 issues       Dense vectors      Scatter coords   0-180 range        with hover info
```

### Performance Characteristics

| Operation | Time | Memory | Device |
|-----------|------|--------|--------|
| Data Collection | ~5 min | 50 MB | CPU |
| Embedding Generation | ~3 min | 4 GB | GPU (CUDA) |
| UMAP Reduction (per month) | ~5 sec | 500 MB | CPU |
| HDBSCAN Clustering (per month) | ~2 sec | 200 MB | CPU |
| Full Pipeline (24 months) | ~8 min total | 4 GB peak | GPU + CPU |
| Dashboard Load | <2 sec | 300 MB | CPU |
| Frame Transition | ~1200ms | Negligible | Browser (WebGL) |

---

## 📖 Interpretation Guide

### Reading the Visualization

#### Spatial Patterns

**Dense Circular Regions**
```
What: Tight cluster of points close together
Means: Documents with very similar semantic content
Example: All issues about "syntax highlighting"
```

**Elongated Clusters**
```
What: Stretched cluster along one direction
Means: Gradient of related topics
Example: Performance issues ranging from minor to critical
```

**Scattered Points (Gray)**
```
What: Isolated points far from clusters
Means: Unique/outlier issues
Example: One-off bug reports, feature requests
```

**Bridge Formations**
```
What: Points connecting two clusters
Means: Issues with mixed themes
Example: Bug affecting both UI and performance
```

#### Temporal Patterns

**Growing Clusters**
```
Month 1: Small cluster (20 docs)
Month 12: Large cluster (100 docs)
Interpretation: Topic gaining attention over time
```

**Splitting Clusters**
```
Month 1: One large cluster
Month 6: Same region, now 2-3 smaller clusters
Interpretation: Topic becoming more specialized
```

**Merging Clusters**
```
Month 1: Two separate clusters
Month 6: Single cluster in same region
Interpretation: Related topics consolidating
```

**Disappearing Clusters**
```
Month 1: Prominent cluster
Month 12: Few/no points in that region
Interpretation: Resolved issues or deprecated feature
```

### Cluster Quality Metrics

#### Good Clustering Indicators
✅ Noise percentage < 10%
✅ Average cluster size: 15-50 documents
✅ Clusters visually separated in 2D space
✅ Consistent cluster count month-to-month
✅ Clear dense regions with semantic meaning

#### Poor Clustering Indicators
❌ Noise percentage > 20%
❌ Extremely large clusters (>500 docs) - too generic
❌ Many tiny clusters (<10 docs) - over-fragmentation
❌ Overlapping clusters in visualization
❌ Wildly varying cluster counts month-to-month

### Common Analysis Questions

**Q: "Why did cluster count drop from 170 to 155?"**
A: Fewer open issues OR increased similarity (more consolidation)

**Q: "Why is noise percentage higher in early months?"**
A: Smaller dataset → less clear patterns → more outliers

**Q: "Why do clusters change position slightly month-to-month?"**
A: UMAP coordinates are relative. Same semantic space, different projection.

**Q: "Can I identify specific topics from the visualization?"**
A: Not directly from colors/positions. Need to inspect hover text or analyze cluster content separately.

---

## 🎓 Advanced Usage

### Comparing Two Months

1. Use month slider to navigate to Month A
2. Take screenshot or note cluster positions
3. Navigate to Month B
4. Observe changes in same spatial regions

### Identifying Trends

```python
# Example: Track largest cluster over time
From Excel file:
- Extract "Top 3 Clusters" column
- Observe recurring large clusters
- Analyze if same semantic regions grow
```

### Export Data

The dashboard doesn't provide direct export, but data is available:
```
data/processed/
├── embeddings.npz         (1024D vectors)
├── umap_2d.npz            (2D coordinates)
└── cluster_labels/        (Per-month labels)
```

---

## 🔧 Troubleshooting

### Dashboard Won't Load
```
Issue: Browser shows "Unable to connect"
Fix: Check terminal for "Starting server on..." message
     Wait 10-20 seconds for data loading
```

### Animation is Choppy
```
Issue: Slow frame transitions
Fix: Reduce speed to 2000ms+ (Slow mode)
     Close other browser tabs
     Check GPU usage if available
```

### Colors Look Random
```
Issue: No obvious color pattern
Expected: Colors ARE randomized month-to-month
Reason: Independent clustering per month (by design)
```

### Points Overlapping
```
Issue: Can't see individual points
Fix: Use zoom tool to investigate dense regions
     Hover over points to see details
     Check cluster size in statistics
```

---

## 📚 Further Reading

### Key Papers
1. **UMAP**: McInnes et al. (2018) - "UMAP: Uniform Manifold Approximation and Projection"
2. **HDBSCAN**: Campello et al. (2013) - "Density-Based Clustering Based on Hierarchical Density Estimates"
3. **BGE Embeddings**: Xiao et al. (2023) - "C-Pack: Packaged Resources To Advance General Chinese Embedding"

### Related Concepts
- Semantic Search
- Document Clustering
- Time Series Analysis
- Dimensionality Reduction
- Density-Based Clustering

---

## 📞 Support

### If Something Breaks

1. **Check Logs**: Look at terminal output for error messages
2. **Restart Server**: Ctrl+C and run `python demo/run_demo.py` again
3. **Clear Cache**: Delete `__pycache__` folders and restart
4. **Reinstall**: `pip install --force-reinstall -r requirements.txt`

### Performance Tips

- **GPU Required**: Embedding generation needs CUDA-capable GPU
- **RAM**: At least 8GB recommended for clustering
- **Browser**: Chrome/Edge recommended for WebGL performance
- **Data Size**: 10K documents is optimal; 100K+ may require parameter tuning

---

## 🎉 Conclusion

This Sequential Clustering Visualization transforms 10,000 text documents into an interactive temporal story. By combining state-of-the-art NLP (BGE embeddings), dimensionality reduction (UMAP), and density-based clustering (HDBSCAN), we can **see** how themes evolve, **track** cluster dynamics, and **understand** temporal patterns in textual data.

### Key Takeaways

✨ **Semantic Embeddings** capture meaning beyond keywords
✨ **UMAP** projects high-dimensional semantics to 2D visualization space
✨ **HDBSCAN** automatically discovers clusters without preset counts
✨ **Month-by-Month** processing reveals temporal evolution
✨ **Interactive Dashboard** makes exploration intuitive and insightful

**Happy Clustering! 🚀**

---

*Last Updated: October 25, 2025*
*Version: 1.0*
*Author: Sequential Clustering Project*
