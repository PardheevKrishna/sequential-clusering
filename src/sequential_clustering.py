"""
Sequential Clustering Engine

Performs month-by-month HDBSCAN clustering with comprehensive logging and state tracking.
"""
import json
import numpy as np
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from tqdm import tqdm
import hdbscan
import umap
from sklearn.preprocessing import StandardScaler
from scipy.spatial.distance import cdist
from utils import Config, clustering_logger


class SequentialClusteringEngine:
    """Performs sequential clustering analysis on time-series document data"""
    
    def __init__(self):
        """Initialize the clustering engine"""
        clustering_logger.info("Initializing Sequential Clustering Engine")
        
        self.min_cluster_size = Config.MIN_CLUSTER_SIZE
        self.min_samples = Config.MIN_SAMPLES
        self.umap_n_components = 2  # Changed to 2D for smooth visualization
        self.umap_n_neighbors = Config.UMAP_N_NEIGHBORS
        self.umap_min_dist = Config.UMAP_MIN_DIST
        
        clustering_logger.info(f"HDBSCAN params: min_cluster_size={self.min_cluster_size}, min_samples={self.min_samples}")
        clustering_logger.info(f"UMAP params: n_components={self.umap_n_components} (2D), n_neighbors={self.umap_n_neighbors}")
        
        self.umap_reducer = None
        self.clusterer = None
        self.monthly_results = []
    
    def organize_by_month(self, issues: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Organize issues by year-month
        
        Args:
            issues: List of issue dictionaries
            
        Returns:
            Dictionary mapping year-month strings to lists of issues
        """
        clustering_logger.info("Organizing documents by month")
        
        monthly_issues = defaultdict(list)
        
        for issue in tqdm(issues, desc="Organizing by month", unit="doc"):
            try:
                created_date = datetime.fromisoformat(issue['created_at'].replace('Z', ''))
                month_key = created_date.strftime('%Y-%m')
                monthly_issues[month_key].append(issue)
            except Exception as e:
                clustering_logger.error(f"Error parsing date for issue {issue['id']}: {e}")
                continue
        
        # Sort months chronologically
        sorted_months = sorted(monthly_issues.keys())
        clustering_logger.info(f"Found {len(sorted_months)} months of data")
        
        for month in sorted_months:
            count = len(monthly_issues[month])
            clustering_logger.info(f"  {month}: {count} documents")
        
        return dict(monthly_issues), sorted_months
    
    def get_open_issues_for_month(self, all_issues: List[Dict], month: str, 
                                   embeddings: np.ndarray, 
                                   issue_to_idx: Dict[str, int]) -> Tuple[List[Dict], np.ndarray, List[int]]:
        """
        Get only open issues for a specific month
        
        Args:
            all_issues: All issues
            month: Month string (YYYY-MM)
            embeddings: All embeddings
            issue_to_idx: Mapping from issue ID to embedding index
            
        Returns:
            Tuple of (open_issues, open_embeddings, open_indices)
        """
        clustering_logger.info(f"Filtering open issues for {month}")
        
        month_date = datetime.strptime(month, '%Y-%m')
        open_issues = []
        open_indices = []
        
        for issue in tqdm(all_issues, desc=f"Filtering {month}", leave=False):
            try:
                created_date = datetime.fromisoformat(issue['created_at'].replace('Z', ''))
                
                # Issue must be created before or during this month
                if created_date > month_date:
                    continue
                
                # Check if issue is still open in this month
                if issue['closed_at']:
                    closed_date = datetime.fromisoformat(issue['closed_at'].replace('Z', ''))
                    # If closed before this month, skip it
                    if closed_date < month_date:
                        continue
                
                # This issue is open during this month
                if issue['id'] in issue_to_idx:
                    open_issues.append(issue)
                    open_indices.append(issue_to_idx[issue['id']])
            
            except Exception as e:
                clustering_logger.error(f"Error processing issue {issue['id']}: {e}")
                continue
        
        open_embeddings = embeddings[open_indices]
        
        clustering_logger.info(f"  {month}: {len(open_issues)} open issues")
        
        return open_issues, open_embeddings, open_indices
    
    def reduce_dimensions(self, embeddings: np.ndarray, fit: bool = True) -> np.ndarray:
        """
        Reduce embedding dimensions using UMAP
        
        Args:
            embeddings: High-dimensional embeddings
            fit: Whether to fit a new UMAP model or use existing
            
        Returns:
            Reduced embeddings
        """
        clustering_logger.info(f"Reducing dimensions from {embeddings.shape[1]} to {self.umap_n_components}D")
        
        if fit or self.umap_reducer is None:
            clustering_logger.info("Fitting new UMAP reducer")
            self.umap_reducer = umap.UMAP(
                n_components=self.umap_n_components,
                n_neighbors=self.umap_n_neighbors,
                min_dist=self.umap_min_dist,
                metric='cosine',
                random_state=42,
                verbose=True
            )
            reduced = self.umap_reducer.fit_transform(embeddings)
        else:
            clustering_logger.info("Using existing UMAP reducer")
            reduced = self.umap_reducer.transform(embeddings)
        
        clustering_logger.info(f"Reduced embeddings shape: {reduced.shape}")
        
        return reduced
    
    def cluster(self, embeddings: np.ndarray) -> Tuple[np.ndarray, hdbscan.HDBSCAN]:
        """
        Perform HDBSCAN clustering
        
        Args:
            embeddings: Embeddings to cluster
            
        Returns:
            Tuple of (cluster_labels, clusterer)
        """
        clustering_logger.info(f"Performing HDBSCAN clustering on {embeddings.shape[0]} documents")
        
        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=self.min_cluster_size,
            min_samples=self.min_samples,
            metric='euclidean',
            cluster_selection_method='eom',
            prediction_data=True
        )
        
        cluster_labels = clusterer.fit_predict(embeddings)
        
        # Analyze clusters
        n_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
        n_noise = list(cluster_labels).count(-1)
        
        clustering_logger.info(f"Clustering complete:")
        clustering_logger.info(f"  Clusters found: {n_clusters}")
        clustering_logger.info(f"  Noise points: {n_noise} ({n_noise/len(cluster_labels)*100:.1f}%)")
        
        # Cluster sizes
        cluster_sizes = defaultdict(int)
        for label in cluster_labels:
            if label != -1:
                cluster_sizes[label] += 1
        
        for cluster_id, size in sorted(cluster_sizes.items()):
            clustering_logger.info(f"  Cluster {cluster_id}: {size} documents")
        
        return cluster_labels, clusterer
    
    def assign_persistent_cluster_ids(self, monthly_results: List[Dict]) -> List[Dict]:
        """
        Assign persistent cluster IDs across months based on centroid similarity.
        This ensures the same cluster gets the same ID across different months.
        
        Args:
            monthly_results: List of monthly clustering results
            
        Returns:
            Updated monthly results with persistent cluster IDs
        """
        clustering_logger.info("Assigning persistent cluster IDs across months")
        
        global_cluster_map = {}  # Maps (month_idx, original_cluster_id) -> persistent_id
        next_persistent_id = 0
        prev_centroids = None
        prev_month_map = {}
        
        for month_idx, month_result in enumerate(monthly_results):
            reduced_emb = month_result['reduced_embeddings']
            labels = month_result['cluster_labels']
            
            # Calculate centroids for this month
            unique_labels = set(labels)
            unique_labels.discard(-1)  # Exclude noise
            
            current_centroids = {}
            for cluster_id in unique_labels:
                mask = labels == cluster_id
                centroid = reduced_emb[mask].mean(axis=0)
                current_centroids[cluster_id] = centroid
            
            # First month: assign sequential IDs
            if prev_centroids is None:
                for cluster_id in sorted(current_centroids.keys()):
                    global_cluster_map[(month_idx, cluster_id)] = next_persistent_id
                    prev_month_map[next_persistent_id] = current_centroids[cluster_id]
                    next_persistent_id += 1
            else:
                # Match current clusters to previous month's clusters
                used_persistent_ids = set()
                
                for cluster_id, centroid in current_centroids.items():
                    # Find closest previous centroid
                    if len(prev_month_map) > 0:
                        prev_ids = list(prev_month_map.keys())
                        prev_cents = np.array([prev_month_map[pid] for pid in prev_ids])
                        distances = cdist([centroid], prev_cents, metric='euclidean')[0]
                        
                        # Use threshold to determine if it's the same cluster
                        min_dist_idx = np.argmin(distances)
                        min_dist = distances[min_dist_idx]
                        threshold = 2.0  # Adjust this threshold as needed
                        
                        if min_dist < threshold and prev_ids[min_dist_idx] not in used_persistent_ids:
                            # Same cluster as previous month
                            persistent_id = prev_ids[min_dist_idx]
                            used_persistent_ids.add(persistent_id)
                        else:
                            # New cluster
                            persistent_id = next_persistent_id
                            next_persistent_id += 1
                    else:
                        # New cluster
                        persistent_id = next_persistent_id
                        next_persistent_id += 1
                    
                    global_cluster_map[(month_idx, cluster_id)] = persistent_id
                    prev_month_map[persistent_id] = centroid
            
            prev_centroids = current_centroids
        
        # Remap cluster labels with persistent IDs
        for month_idx, month_result in enumerate(monthly_results):
            old_labels = month_result['cluster_labels']
            new_labels = np.copy(old_labels)
            
            for i, old_label in enumerate(old_labels):
                if old_label != -1:  # Skip noise
                    new_labels[i] = global_cluster_map[(month_idx, old_label)]
            
            month_result['cluster_labels'] = new_labels
            month_result['original_cluster_labels'] = old_labels
        
        clustering_logger.info(f"Assigned {next_persistent_id} unique persistent cluster IDs across all months")
        return monthly_results
    
    def process_sequential_clustering(self, issues: List[Dict], embeddings: np.ndarray) -> List[Dict]:
        """
        Process sequential clustering month by month
        
        Args:
            issues: List of all issues
            embeddings: All embeddings array
            
        Returns:
            List of monthly clustering results
        """
        clustering_logger.info("="*80)
        clustering_logger.info("Starting sequential clustering analysis")
        clustering_logger.info("="*80)
        
        # Create issue ID to index mapping
        clustering_logger.info("Creating issue ID to embedding index mapping")
        issue_to_idx = {issue['id']: idx for idx, issue in enumerate(issues)}
        
        # Organize by month
        monthly_issues, sorted_months = self.organize_by_month(issues)
        
        # Fit UMAP on all data once
        clustering_logger.info("Fitting UMAP on full dataset for consistent projection")
        full_reduced = self.reduce_dimensions(embeddings, fit=True)
        
        # Save UMAP projection for all data
        all_umap_coords = {issue['id']: full_reduced[idx] for issue, idx in zip(issues, range(len(issues)))}
        
        # Process each month
        monthly_results = []
        
        for month in tqdm(sorted_months, desc="Processing months", unit="month"):
            clustering_logger.info(f"\n{'='*80}")
            clustering_logger.info(f"Processing month: {month}")
            clustering_logger.info(f"{'='*80}")
            
            # Get open issues for this month
            open_issues, open_embeddings, open_indices = self.get_open_issues_for_month(
                issues, month, embeddings, issue_to_idx
            )
            
            if len(open_issues) < self.min_cluster_size:
                clustering_logger.warning(f"Too few documents in {month} ({len(open_issues)}), skipping")
                continue
            
            # Get UMAP coordinates for open issues
            month_reduced = full_reduced[open_indices]
            
            # Cluster
            cluster_labels, clusterer = self.cluster(month_reduced)
            
            # Store results
            month_result = {
                'month': month,
                'n_documents': len(open_issues),
                'n_clusters': len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0),
                'n_noise': list(cluster_labels).count(-1),
                'issues': open_issues,
                'embeddings': open_embeddings,
                'reduced_embeddings': month_reduced,
                'cluster_labels': cluster_labels,
                'clusterer': clusterer,
                'open_indices': open_indices
            }
            
            monthly_results.append(month_result)
            
            clustering_logger.info(f"Month {month} complete:")
            clustering_logger.info(f"  Documents: {month_result['n_documents']}")
            clustering_logger.info(f"  Clusters: {month_result['n_clusters']}")
            clustering_logger.info(f"  Noise: {month_result['n_noise']}")
        
        clustering_logger.info("="*80)
        clustering_logger.info(f"Sequential clustering complete: {len(monthly_results)} months processed")
        clustering_logger.info("="*80)
        
        self.monthly_results = monthly_results
        return monthly_results
    
    def save_results(self, monthly_results: List[Dict], filename: str = 'clustering_results.npz'):
        """
        Save clustering results
        
        Args:
            monthly_results: List of monthly results dictionaries
            filename: Output filename
        """
        output_path = Config.PROCESSED_DATA_DIR / filename
        clustering_logger.info(f"Saving clustering results to {output_path}")
        
        try:
            # Prepare data for saving
            save_data = {
                'months': [r['month'] for r in monthly_results],
                'n_documents': [r['n_documents'] for r in monthly_results],
                'n_clusters': [r['n_clusters'] for r in monthly_results],
            }
            
            # Save arrays
            for i, result in enumerate(monthly_results):
                save_data[f'month_{i}_reduced'] = result['reduced_embeddings']
                save_data[f'month_{i}_labels'] = result['cluster_labels']
                save_data[f'month_{i}_indices'] = result['open_indices']
            
            np.savez_compressed(output_path, **save_data)
            
            # Save detailed results as JSON
            json_path = output_path.with_suffix('.json')
            json_data = []
            for result in monthly_results:
                json_data.append({
                    'month': result['month'],
                    'n_documents': result['n_documents'],
                    'n_clusters': result['n_clusters'],
                    'n_noise': result['n_noise'],
                    'issue_ids': [issue['id'] for issue in result['issues']],
                    'cluster_labels': result['cluster_labels'].tolist()
                })
            
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2)
            
            clustering_logger.info(f"Saved clustering results to {output_path}")
            clustering_logger.info(f"Saved metadata to {json_path}")
        
        except Exception as e:
            clustering_logger.error(f"Failed to save results: {e}")
            raise
    
    def load_results(self, filename: str = 'clustering_results.npz') -> List[Dict]:
        """
        Load clustering results
        
        Args:
            filename: Input filename
            
        Returns:
            List of monthly results
        """
        input_path = Config.PROCESSED_DATA_DIR / filename
        json_path = input_path.with_suffix('.json')
        
        clustering_logger.info(f"Loading clustering results from {input_path}")
        
        try:
            # Load arrays
            data = np.load(input_path, allow_pickle=True)
            
            # Load JSON metadata
            with open(json_path, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
            
            clustering_logger.info(f"Loaded {len(json_data)} months of clustering results")
            return json_data
        
        except Exception as e:
            clustering_logger.error(f"Failed to load results: {e}")
            raise


def main():
    """Main execution function"""
    clustering_logger.info("Starting sequential clustering script")
    
    try:
        # Load embeddings
        from embedding_generator import EmbeddingGenerator
        generator = EmbeddingGenerator()
        issues, embeddings = generator.load_embeddings()
        
        # Initialize clustering engine
        engine = SequentialClusteringEngine()
        
        # Process sequential clustering
        monthly_results = engine.process_sequential_clustering(issues, embeddings)
        
        # Save results
        engine.save_results(monthly_results)
        
        clustering_logger.info("Sequential clustering completed successfully!")
        
    except KeyboardInterrupt:
        clustering_logger.warning("Sequential clustering interrupted by user")
    except Exception as e:
        clustering_logger.error(f"Sequential clustering failed: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    main()
