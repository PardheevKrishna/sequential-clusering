"""
Configuration management
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration"""
    
    # Paths
    BASE_DIR = Path(__file__).parent.parent.parent
    DATA_DIR = BASE_DIR / 'data'
    RAW_DATA_DIR = DATA_DIR / 'raw'
    PROCESSED_DATA_DIR = DATA_DIR / 'processed'
    EXPORTS_DIR = DATA_DIR / 'exports'
    LOGS_DIR = BASE_DIR / 'logs'
    
    # Data Collection
    TARGET_DOCUMENTS: int = int(os.getenv('TARGET_DOCUMENTS', '10000'))
    START_DATE: str = os.getenv('START_DATE', '2023-01-01')
    END_DATE: str = os.getenv('END_DATE', '2024-12-31')
    
    # Public data sources (no API required)
    DATA_SOURCES = {
        'arxiv': {
            'enabled': True,
            'categories': ['q-fin.GN', 'q-fin.CP', 'q-fin.PM', 'q-fin.RM'],  # Quantitative Finance
            'base_url': 'http://export.arxiv.org/api/query'
        },
        'sec_filings': {
            'enabled': True,
            'url': 'https://www.sec.gov/cgi-bin/browse-edgar',
            'forms': ['10-K', '10-Q', '8-K']
        },
        'fed_speeches': {
            'enabled': True,
            'url': 'https://www.federalreserve.gov/newsevents/speeches.htm'
        },
        'bis_papers': {
            'enabled': True,
            'url': 'https://www.bis.org/list/index.htm'
        }
    }
    
    # Scraping settings
    REQUEST_DELAY: float = 1.0  # Delay between requests (seconds)
    MAX_RETRIES: int = 3
    TIMEOUT: int = 30
    
    # Embedding Model
    EMBEDDING_MODEL: str = os.getenv('EMBEDDING_MODEL', 'BAAI/bge-large-en-v1.5')
    BATCH_SIZE: int = int(os.getenv('BATCH_SIZE', '32'))
    DEVICE: str = os.getenv('DEVICE', 'cuda')
    MAX_LENGTH: int = 512
    
    # Clustering
    MIN_CLUSTER_SIZE: int = int(os.getenv('MIN_CLUSTER_SIZE', '15'))
    MIN_SAMPLES: int = int(os.getenv('MIN_SAMPLES', '5'))
    UMAP_N_COMPONENTS: int = 3
    UMAP_N_NEIGHBORS: int = 15
    UMAP_MIN_DIST: float = 0.1
    
    # UI Settings
    DASH_HOST: str = '0.0.0.0'
    DASH_PORT: int = 8050
    DASH_DEBUG: bool = True
    
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories if they don't exist"""
        for directory in [cls.RAW_DATA_DIR, cls.PROCESSED_DATA_DIR, 
                         cls.EXPORTS_DIR, cls.LOGS_DIR]:
            directory.mkdir(parents=True, exist_ok=True)


# Initialize directories
Config.ensure_directories()
