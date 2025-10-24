# Excel File Structure Reference

## 📋 Complete Column Definitions

### File: `sequential_clustering_data.xlsx`

---

## Sheet 1: Issues_Data (Main Dataset)

**Total Rows:** 10,000 GitHub issues  
**Total Columns:** 16  
**Size:** ~48 MB

### Column Reference

#### 1. **id** 
- **Type:** Integer (Large)
- **Description:** Unique GitHub issue identifier assigned by GitHub API
- **Example:** `1234567890`
- **Use Case:** Primary key, deduplication
- **Nullable:** No

#### 2. **number**
- **Type:** Integer
- **Description:** Sequential issue number within the repository
- **Example:** `12345`
- **Use Case:** Human-readable reference, URL construction
- **Nullable:** No

#### 3. **status**
- **Type:** String (Enum)
- **Description:** Current state of the issue
- **Possible Values:** `open`, `closed`
- **Example:** `open`
- **Use Case:** Filtering active vs resolved issues
- **Nullable:** No

#### 4. **title**
- **Type:** Text (Short)
- **Description:** Issue title/headline (GitHub issue title)
- **Max Length:** ~256 characters
- **Example:** `Add support for dark mode in settings panel`
- **Use Case:** Quick overview, search, clustering input
- **Nullable:** No

#### 5. **created_date**
- **Type:** DateTime (ISO 8601)
- **Description:** Timestamp when issue was first created
- **Format:** `YYYY-MM-DDTHH:MM:SSZ` (UTC)
- **Example:** `2023-01-15T10:30:00Z`
- **Use Case:** Time series analysis, monthly filtering
- **Nullable:** No

#### 6. **closed_date**
- **Type:** DateTime (ISO 8601)
- **Description:** Timestamp when issue was closed (if closed)
- **Format:** `YYYY-MM-DDTHH:MM:SSZ` (UTC)
- **Example:** `2023-02-20T14:15:00Z`
- **Use Case:** Resolution time calculation, lifecycle analysis
- **Nullable:** Yes (empty for open issues)

#### 7. **updated_date**
- **Type:** DateTime (ISO 8601)
- **Description:** Timestamp of last update to the issue
- **Format:** `YYYY-MM-DDTHH:MM:SSZ` (UTC)
- **Example:** `2023-03-01T09:00:00Z`
- **Use Case:** Activity tracking, recent changes
- **Nullable:** No

#### 8. **description**
- **Type:** Text (Truncated)
- **Description:** First 500 characters of issue body/description
- **Max Length:** 500 characters
- **Example:** `This feature would allow users to switch between light and dark themes...`
- **Use Case:** Preview in Excel, quick reading
- **Nullable:** Yes (empty if no description)

#### 9. **document_content**
- **Type:** Text (Full)
- **Description:** Complete document text = `title + "\n\n" + full_body`
- **Max Length:** Unlimited
- **Example:** 
  ```
  Add support for dark mode in settings panel
  
  This feature would allow users to switch between light and 
  dark themes. Current UI only supports light mode which causes
  eye strain during night coding sessions...
  ```
- **Use Case:** Full text for clustering, analysis, reading
- **Nullable:** No (at minimum contains title)

#### 10. **embedding_preview**
- **Type:** String (CSV)
- **Description:** First 100 dimensions of the 1024D embedding vector
- **Format:** Comma-separated floating point numbers (6 decimal places)
- **Example:** `0.123456,-0.234567,0.345678,-0.456789,...`
- **Use Case:** Preview in Excel, debugging, validation
- **Length:** ~900 characters
- **Nullable:** No

#### 11. **embedding_full** ⭐ CRITICAL FOR CLUSTERING
- **Type:** String (Hexadecimal)
- **Description:** Complete 1024-dimensional embedding vector encoded as hex string
- **Encoding:** 
  - NumPy array (float32) → bytes → hexadecimal string
  - Each float32 = 4 bytes = 8 hex characters
  - Total: 1024 floats × 8 hex chars = 8,192 characters
- **Example:** `3f8d4e903e9a5c28bf1234ab...` (8,192 chars)
- **Use Case:** 
  - **Primary clustering input**
  - Decoded to numpy array for UMAP/HDBSCAN
  - Semantic similarity calculations
- **Decoding:**
  ```python
  hex_string = "3f8d4e90..."
  bytes_data = bytes.fromhex(hex_string)
  embedding = np.frombuffer(bytes_data, dtype=np.float32)
  # Result: array of 1024 floats
  ```
- **Nullable:** No

#### 12. **embedding_dims**
- **Type:** Integer
- **Description:** Number of dimensions in the embedding vector
- **Value:** Always `1024` (BGE-Large model dimension)
- **Example:** `1024`
- **Use Case:** Validation, metadata
- **Nullable:** No

#### 13. **labels**
- **Type:** String (CSV)
- **Description:** Comma-separated list of GitHub labels
- **Format:** Label names separated by commas (no spaces)
- **Example:** `bug,enhancement,help-wanted`
- **Use Case:** 
  - Categorization
  - Filtering by topic
  - Understanding issue types
- **Nullable:** Yes (empty string if no labels)
- **Parsing:**
  ```python
  label_list = row['labels'].split(',') if row['labels'] else []
  ```

#### 14. **author**
- **Type:** String
- **Description:** GitHub username of issue creator
- **Example:** `username123`
- **Use Case:** 
  - Author analysis
  - Contribution tracking
  - Filtering by user
- **Nullable:** No

#### 15. **comments_count**
- **Type:** Integer
- **Description:** Number of comments/replies on the issue
- **Range:** 0 to ~100+ (varies)
- **Example:** `5`
- **Use Case:** 
  - Engagement metric
  - Popularity indicator
  - Discussion depth
- **Nullable:** No (0 if no comments)

#### 16. **url**
- **Type:** URL (String)
- **Description:** Direct GitHub link to the issue page
- **Format:** `https://github.com/{owner}/{repo}/issues/{number}`
- **Example:** `https://github.com/microsoft/vscode/issues/12345`
- **Use Case:** 
  - Reference back to source
  - Click-through from analysis
  - Verification
- **Nullable:** No

---

## Sheet 2: Summary (Metadata)

**Purpose:** High-level statistics and metadata

| Metric | Description | Example Value |
|--------|-------------|---------------|
| Total Issues | Count of all issues | `10000` |
| Open Issues | Count with status='open' | `6234` |
| Closed Issues | Count with status='closed' | `3766` |
| Embedding Dimensions | Size of embedding vectors | `1024` |
| Date Range Start | Earliest created_date | `2023-01-01T00:15:22Z` |
| Date Range End | Latest created_date | `2024-12-31T23:45:10Z` |
| Total Authors | Unique author count | `2847` |
| Avg Comments per Issue | Mean of comments_count | `3.42` |

---

## Sheet 3: Column_Descriptions

**Purpose:** Reference documentation for each column

Contains two columns:
1. **Column**: Name of the column
2. **Description**: Detailed explanation

Same information as "Column Reference" above, but in tabular format for in-Excel reference.

---

## 🔍 How Columns Are Used in Demo

### For Monthly Filtering
```python
# Filter issues created in January 2023
month_start = pd.Timestamp('2023-01-01')
month_end = pd.Timestamp('2023-01-31')
january_issues = df[
    (df['created_date'] >= month_start) & 
    (df['created_date'] <= month_end)
]
```

### For Clustering
```python
# 1. Extract embeddings
embeddings = []
for hex_str in df['embedding_full']:
    embedding_bytes = bytes.fromhex(hex_str)
    embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
    embeddings.append(embedding)
embeddings = np.array(embeddings)  # Shape: (10000, 1024)

# 2. Run UMAP
from umap import UMAP
reducer = UMAP(n_components=2, metric='cosine')
coords_2d = reducer.fit_transform(embeddings)  # Shape: (10000, 2)

# 3. Run HDBSCAN
from hdbscan import HDBSCAN
clusterer = HDBSCAN(min_cluster_size=15)
labels = clusterer.fit_predict(coords_2d)
```

### For Visualization
```python
# Create scatter plot
import plotly.graph_objects as go

fig = go.Figure(data=go.Scatter(
    x=coords_2d[:, 0],
    y=coords_2d[:, 1],
    mode='markers',
    marker=dict(
        size=8,
        color=labels,  # Cluster colors
        colorscale='Viridis'
    ),
    text=df['title'],  # Hover text
    customdata=df[['author', 'comments_count', 'status']],
    hovertemplate='<b>%{text}</b><br>' +
                  'Author: %{customdata[0]}<br>' +
                  'Comments: %{customdata[1]}<br>' +
                  'Status: %{customdata[2]}<extra></extra>'
))
```

---

## 📊 Data Quality Metrics

### Completeness
- **id, number, status, title, created_date:** 100% populated
- **closed_date:** ~38% populated (only closed issues)
- **description:** ~95% populated (some issues have no body)
- **embedding_full:** 100% populated (mandatory for clustering)
- **labels:** ~70% populated (not all issues are labeled)
- **author:** 100% populated
- **comments_count:** 100% populated (0 if no comments)
- **url:** 100% populated

### Data Types
- **Integers:** id, number, embedding_dims, comments_count
- **Strings:** status, title, description, document_content, labels, author, url
- **DateTimes:** created_date, closed_date, updated_date
- **Hex Strings:** embedding_full
- **CSV Strings:** embedding_preview, labels

### Size Estimates
- **Per Row (Average):** ~5 KB
- **10,000 Rows:** ~50 MB
- **Excel File:** 48.41 MB (compressed)

---

## 🔧 Working with Embeddings

### Decoding embedding_full

```python
import numpy as np

def decode_embedding(hex_string: str) -> np.ndarray:
    """Convert hex string back to 1024D embedding vector"""
    # Convert hex to bytes
    embedding_bytes = bytes.fromhex(hex_string)
    
    # Convert bytes to float32 array
    embedding = np.frombuffer(embedding_bytes, dtype=np.float32)
    
    # Verify shape
    assert embedding.shape == (1024,), f"Expected 1024D, got {embedding.shape}"
    
    return embedding

# Example usage
hex_str = df.loc[0, 'embedding_full']
embedding = decode_embedding(hex_str)
print(f"Embedding shape: {embedding.shape}")
print(f"First 5 values: {embedding[:5]}")
```

### Encoding embedding to hex

```python
def encode_embedding(embedding: np.ndarray) -> str:
    """Convert 1024D embedding to hex string for storage"""
    # Ensure float32 type
    embedding = embedding.astype(np.float32)
    
    # Convert to bytes
    embedding_bytes = embedding.tobytes()
    
    # Convert to hex string
    hex_string = embedding_bytes.hex()
    
    return hex_string

# Example usage
embedding = np.random.randn(1024).astype(np.float32)
hex_str = encode_embedding(embedding)
print(f"Hex string length: {len(hex_str)}")  # Should be 8192
```

---

## 📈 Excel Formulas & Analysis

### Count Issues by Status
```excel
=COUNTIF(C:C, "open")     # Open issues
=COUNTIF(C:C, "closed")   # Closed issues
```

### Calculate Average Resolution Time
```excel
# In new column
=IF(F2<>"", F2-E2, "")    # closed_date - created_date

# Average (in days)
=AVERAGE(NewColumn) * 1   # Convert to days
```

### Find Most Active Authors
```excel
# Pivot Table
- Rows: author (column N)
- Values: Count of id
- Sort: Descending
```

### Issues by Month
```excel
# New column with month
=TEXT(E2, "YYYY-MM")      # Extract month from created_date

# Count by month
Pivot Table:
- Rows: Month column
- Values: Count of id
```

---

## 🎯 Key Takeaways

### What Makes This Excel Unique

1. **Complete Dataset**: All 10,000 issues with full information
2. **Embedded ML Vectors**: 1024D semantic embeddings included
3. **Ready for Clustering**: Load → Decode → Cluster → Visualize
4. **Human-Readable**: Open in Excel to browse and analyze
5. **Self-Contained**: No external files or APIs needed
6. **Reproducible**: Same data every time
7. **Professional**: Enterprise-quality structure

### Best Practices

✅ **DO:**
- Use `embedding_full` for clustering (not preview)
- Filter by `created_date` for temporal analysis
- Parse `labels` by splitting on comma
- Check `status` when calculating resolution metrics
- Use `url` to reference original issues

❌ **DON'T:**
- Don't use `embedding_preview` for clustering (only 100D)
- Don't assume `closed_date` is populated
- Don't parse `description` for full text (use `document_content`)
- Don't modify `embedding_full` manually (decoding is complex)

---

**This Excel file is the complete, self-contained dataset for sequential clustering!** 🎉
