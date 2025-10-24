"""
Embedding Generator using BGE-Large model

Generates high-quality embeddings using GPU acceleration with comprehensive logging.
"""
import json
import numpy as np
import torch
from pathlib import Path
from typing import List, Dict, Optional
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
from utils import Config, embedding_logger


class EmbeddingGenerator:
    """Generate embeddings for documents using BGE-Large model"""
    
    def __init__(self, model_name: str = None, device: str = None, batch_size: int = None):
        """
        Initialize the embedding generator
        
        Args:
            model_name: Name of the sentence transformer model
            device: Device to use ('cuda' or 'cpu')
            batch_size: Batch size for processing
        """
        embedding_logger.info("Initializing Embedding Generator")
        
        self.model_name = model_name or Config.EMBEDDING_MODEL
        self.device = device or Config.DEVICE
        self.batch_size = batch_size or Config.BATCH_SIZE
        
        embedding_logger.info(f"Model: {self.model_name}")
        embedding_logger.info(f"Device: {self.device}")
        embedding_logger.info(f"Batch size: {self.batch_size}")
        
        # Check CUDA availability
        if self.device == 'cuda' and not torch.cuda.is_available():
            embedding_logger.warning("CUDA not available, falling back to CPU")
            self.device = 'cpu'
        
        if self.device == 'cuda':
            embedding_logger.info(f"GPU: {torch.cuda.get_device_name(0)}")
            embedding_logger.info(f"CUDA Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
        
        # Load model
        embedding_logger.info("Loading model... (this may take a few minutes)")
        self.model = self._load_model()
        embedding_logger.info("Model loaded successfully!")
        
        # Get embedding dimension
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        embedding_logger.info(f"Embedding dimension: {self.embedding_dim}")
    
    def _load_model(self) -> SentenceTransformer:
        """
        Load the sentence transformer model
        
        Returns:
            Loaded SentenceTransformer model
        """
        try:
            model = SentenceTransformer(self.model_name, device=self.device)
            
            # Set model to evaluation mode
            model.eval()
            
            return model
        
        except Exception as e:
            embedding_logger.error(f"Failed to load model: {e}")
            raise
    
    def generate_embeddings(self, texts: List[str], show_progress: bool = True) -> np.ndarray:
        """
        Generate embeddings for a list of texts
        
        Args:
            texts: List of text strings to embed
            show_progress: Whether to show progress bar
            
        Returns:
            NumPy array of embeddings (shape: [num_texts, embedding_dim])
        """
        embedding_logger.info(f"Generating embeddings for {len(texts)} texts")
        
        if not texts:
            embedding_logger.warning("Empty text list provided")
            return np.array([])
        
        # Add instruction prefix for BGE models (improves performance)
        if 'bge' in self.model_name.lower():
            embedding_logger.info("Adding BGE instruction prefix")
            texts = [f"Represent this document for retrieval: {text}" for text in texts]
        
        try:
            # Generate embeddings with progress bar
            embeddings = self.model.encode(
                texts,
                batch_size=self.batch_size,
                show_progress_bar=show_progress,
                convert_to_numpy=True,
                normalize_embeddings=True  # L2 normalization
            )
            
            embedding_logger.info(f"Generated embeddings shape: {embeddings.shape}")
            embedding_logger.info(f"Embedding dtype: {embeddings.dtype}")
            embedding_logger.info(f"Memory size: {embeddings.nbytes / 1024 / 1024:.2f} MB")
            
            return embeddings
        
        except Exception as e:
            embedding_logger.error(f"Failed to generate embeddings: {e}")
            raise
    
    def process_issues(self, issues: List[Dict]) -> tuple[List[Dict], np.ndarray]:
        """
        Process issues and generate embeddings
        
        Args:
            issues: List of issue dictionaries
            
        Returns:
            Tuple of (processed_issues, embeddings_array)
        """
        embedding_logger.info("="*80)
        embedding_logger.info("Starting embedding generation")
        embedding_logger.info("="*80)
        
        embedding_logger.info(f"Processing {len(issues)} issues")
        
        # Extract texts to embed (title + description)
        texts = []
        valid_issues = []
        
        embedding_logger.info("Extracting text content from issues")
        for issue in tqdm(issues, desc="Extracting texts", unit="issue"):
            content = issue.get('content', '')
            
            # Skip issues with empty content
            if not content or len(content.strip()) < 10:
                embedding_logger.warning(f"Skipping issue {issue['id']} - insufficient content")
                continue
            
            texts.append(content)
            valid_issues.append(issue)
        
        embedding_logger.info(f"Valid issues for embedding: {len(valid_issues)}")
        
        if not texts:
            embedding_logger.error("No valid texts to embed")
            raise ValueError("No valid texts found")
        
        # Generate embeddings
        embedding_logger.info("Generating embeddings (this may take several minutes)...")
        embeddings = self.generate_embeddings(texts, show_progress=True)
        
        # Verify embeddings
        self._verify_embeddings(embeddings)
        
        embedding_logger.info("="*80)
        embedding_logger.info("Embedding generation complete")
        embedding_logger.info("="*80)
        
        return valid_issues, embeddings
    
    def _verify_embeddings(self, embeddings: np.ndarray):
        """
        Verify embedding quality
        
        Args:
            embeddings: NumPy array of embeddings
        """
        embedding_logger.info("Verifying embedding quality...")
        
        # Check for NaN or Inf values
        if np.isnan(embeddings).any():
            embedding_logger.error("Embeddings contain NaN values!")
            raise ValueError("Invalid embeddings: contains NaN")
        
        if np.isinf(embeddings).any():
            embedding_logger.error("Embeddings contain Inf values!")
            raise ValueError("Invalid embeddings: contains Inf")
        
        # Check normalization
        norms = np.linalg.norm(embeddings, axis=1)
        mean_norm = norms.mean()
        embedding_logger.info(f"Mean embedding norm: {mean_norm:.6f} (should be ~1.0 if normalized)")
        
        if not np.allclose(norms, 1.0, atol=0.01):
            embedding_logger.warning("Embeddings may not be properly normalized")
        
        # Statistical summary
        embedding_logger.info(f"Embedding statistics:")
        embedding_logger.info(f"  Mean: {embeddings.mean():.6f}")
        embedding_logger.info(f"  Std: {embeddings.std():.6f}")
        embedding_logger.info(f"  Min: {embeddings.min():.6f}")
        embedding_logger.info(f"  Max: {embeddings.max():.6f}")
        
        embedding_logger.info("Embeddings verified successfully!")
    
    def save_embeddings(self, issues: List[Dict], embeddings: np.ndarray, 
                       filename: str = 'embedded_issues.npz'):
        """
        Save issues and embeddings to file
        
        Args:
            issues: List of issue dictionaries
            embeddings: NumPy array of embeddings
            filename: Output filename
        """
        output_path = Config.PROCESSED_DATA_DIR / filename
        embedding_logger.info(f"Saving embeddings to {output_path}")
        
        try:
            # Save embeddings as compressed NPZ
            np.savez_compressed(
                output_path,
                embeddings=embeddings,
                ids=[issue['id'] for issue in issues],
                allow_pickle=True
            )
            
            # Save issues metadata as JSON
            json_path = output_path.with_suffix('.json')
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(issues, f, indent=2, ensure_ascii=False)
            
            embedding_logger.info(f"Successfully saved embeddings to {output_path}")
            embedding_logger.info(f"Embeddings file size: {output_path.stat().st_size / 1024 / 1024:.2f} MB")
            embedding_logger.info(f"Metadata file size: {json_path.stat().st_size / 1024 / 1024:.2f} MB")
        
        except Exception as e:
            embedding_logger.error(f"Failed to save embeddings: {e}")
            raise
    
    def load_embeddings(self, filename: str = 'embedded_issues.npz') -> tuple[List[Dict], np.ndarray]:
        """
        Load issues and embeddings from file
        
        Args:
            filename: Input filename
            
        Returns:
            Tuple of (issues, embeddings)
        """
        embeddings_path = Config.PROCESSED_DATA_DIR / filename
        json_path = embeddings_path.with_suffix('.json')
        
        embedding_logger.info(f"Loading embeddings from {embeddings_path}")
        
        try:
            # Load embeddings
            data = np.load(embeddings_path, allow_pickle=True)
            embeddings = data['embeddings']
            
            # Load metadata
            with open(json_path, 'r', encoding='utf-8') as f:
                issues = json.load(f)
            
            embedding_logger.info(f"Successfully loaded {len(issues)} issues and embeddings")
            embedding_logger.info(f"Embeddings shape: {embeddings.shape}")
            
            return issues, embeddings
        
        except FileNotFoundError:
            embedding_logger.error(f"File not found: {embeddings_path}")
            raise
        except Exception as e:
            embedding_logger.error(f"Failed to load embeddings: {e}")
            raise


def main():
    """Main execution function"""
    embedding_logger.info("Starting embedding generation script")
    
    try:
        # Initialize generator
        generator = EmbeddingGenerator()
        
        # Load issues
        from data_collector import FreeDataCollector
        collector = FreeDataCollector()
        issues = collector.load_documents()
        
        # Generate embeddings
        valid_issues, embeddings = generator.process_issues(issues)
        
        # Save embeddings
        generator.save_embeddings(valid_issues, embeddings)
        
        embedding_logger.info("Embedding generation completed successfully!")
        
    except KeyboardInterrupt:
        embedding_logger.warning("Embedding generation interrupted by user")
    except Exception as e:
        embedding_logger.error(f"Embedding generation failed: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    main()
