# Sequential Clustering Visualization System

A dynamic clustering visualization system that shows how document clusters evolve over time with beautiful animated transitions.

## Features

- 📊 Downloads 10,000+ documents from FREE public sources (NO API required!)
  - arXiv (Quantitative Finance papers)
  - SEC EDGAR filings
  - Realistic synthetic banking data
- 🧠 Embeddings using state-of-the-art BGE-Large-v1.5 model (GPU-accelerated)
- 🔍 HDBSCAN clustering for automatic cluster discovery
- 📈 Interactive 3D visualization with Plotly Dash
- 🎬 Smooth animated transitions between months
- 📁 Excel export with all metadata and embeddings
- 📝 Comprehensive logging and progress tracking with tqdm

## Hardware Requirements

- GPU: RTX 4070 Ti Super (or similar, 16GB+ VRAM recommended)
- RAM: 32GB
- CPU: Ryzen 7 9800X3D (or equivalent)

## Installation

1. Create virtual environment:
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment (optional):
```bash
Copy-Item .env.example .env
# Edit .env if you want to customize settings
```

## Usage

### Option 1: Run Complete Pipeline (Recommended)
```bash
python src/main.py
```

This will automatically:
1. Collect 10,000 documents from free sources
2. Generate embeddings with BGE-Large
3. Perform sequential clustering
4. Export to Excel
5. Prompt you to launch the UI

### Option 2: Run Individual Steps

1. **Collect Data**:
```bash
python src/data_collector.py
```

2. **Generate Embeddings**:
```bash
python src/embedding_generator.py
```

3. **Run Clustering**:
```bash
python src/sequential_clustering.py
```

4. **Export to Excel**:
```bash
python src/excel_exporter.py
```

5. **Launch UI**:
```bash
python src/app.py
```

Then open browser to http://localhost:8050

### Option 3: Run Specific Step
```bash
python src/main.py --step collect   # Data collection only
python src/main.py --step embed     # Embedding generation only
python src/main.py --step cluster   # Clustering only
python src/main.py --step export    # Excel export only
python src/main.py --step ui        # Launch UI only
```

## Project Structure

```
sequential_clustering/
├── src/
│   ├── data_collector.py       # GitHub issues scraper
│   ├── embedding_generator.py  # GPU-accelerated embeddings
│   ├── sequential_clustering.py # HDBSCAN clustering
│   ├── excel_exporter.py       # Excel output
│   ├── app.py                  # Dash UI
│   └── utils/
│       ├── logger.py           # Logging setup
│       └── config.py           # Configuration
├── data/
│   ├── raw/                    # Raw GitHub issues
│   ├── processed/              # Embeddings and clusters
│   └── exports/                # Excel files
└── logs/                       # Application logs
```

## License

MIT
