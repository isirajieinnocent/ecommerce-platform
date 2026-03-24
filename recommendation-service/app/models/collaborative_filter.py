"""
Collaborative Filtering model using user-based and item-based approaches.
Uses cosine similarity to find similar users/items.
"""
import logging
from typing import Dict, List, Optional, Tuple
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class CollaborativeFilter:
    """
    User-based collaborative filtering.
    Recommends products that similar users have interacted with.
    """

    def __init__(self):
        self.user_item_matrix: Optional[np.ndarray] = None
        self.user_ids: List[str] = []
        self.item_ids: List[str] = []
        self.user_similarity_matrix: Optional[np.ndarray] = None

    def fit(self, interactions: Dict[str, Dict[str, float]]):
        """
        Fit the model on user-item interactions.

        Args:
            interactions: {user_id: {product_id: score, ...}, ...}
        """
        if not interactions:
            logger.warning("No interactions data to fit")
            return

        self.user_ids = list(interactions.keys())
        all_items = set()
        for user_interactions in interactions.values():
            all_items.update(user_interactions.keys())
        self.item_ids = list(all_items)

        # Build user-item matrix
        user_idx = {uid: i for i, uid in enumerate(self.user_ids)}
        item_idx = {iid: i for i, iid in enumerate(self.item_ids)}

        matrix = np.zeros((len(self.user_ids), len(self.item_ids)))
        for user_id, user_interactions in interactions.items():
            for product_id, score in user_interactions.items():
                if product_id in item_idx:
                    matrix[user_idx[user_id]][item_idx[product_id]] = score

        self.user_item_matrix = matrix

        # Compute user-user cosine similarity
        if matrix.shape[0] > 1:
            self.user_similarity_matrix = cosine_similarity(matrix)
            logger.info(f"Fitted collaborative filter: {len(self.user_ids)} users, {len(self.item_ids)} items")
        else:
            logger.warning("Not enough users to compute similarity")

    def recommend_for_user(
        self,
        user_id: str,
        n_recommendations: int = 10,
        exclude_interacted: bool = True
    ) -> List[Tuple[str, float]]:
        """
        Generate top-N product recommendations for a user.

        Returns:
            List of (product_id, score) tuples, sorted by score descending.
        """
        if self.user_item_matrix is None or user_id not in self.user_ids:
            return self._fallback_popular()

        user_idx_map = {uid: i for i, uid in enumerate(self.user_ids)}
        item_idx_map = {iid: i for i, iid in enumerate(self.item_ids)}

        u_idx = user_idx_map[user_id]
        user_vector = self.user_item_matrix[u_idx]

        # Find k most similar users (excluding self)
        if self.user_similarity_matrix is None:
            return self._fallback_popular()

        similarities = self.user_similarity_matrix[u_idx].copy()
        similarities[u_idx] = 0  # Exclude self

        top_user_indices = np.argsort(similarities)[::-1][:20]

        # Weighted sum of similar users' interactions
        predicted_scores = np.zeros(len(self.item_ids))
        sim_sum = 0.0

        for other_idx in top_user_indices:
            sim = similarities[other_idx]
            if sim <= 0:
                continue
            predicted_scores += sim * self.user_item_matrix[other_idx]
            sim_sum += sim

        if sim_sum > 0:
            predicted_scores /= sim_sum

        # Optionally exclude already-interacted items
        if exclude_interacted:
            interacted_mask = user_vector > 0
            predicted_scores[interacted_mask] = 0

        # Get top N
        top_item_indices = np.argsort(predicted_scores)[::-1][:n_recommendations]
        recommendations = [
            (self.item_ids[i], float(predicted_scores[i]))
            for i in top_item_indices
            if predicted_scores[i] > 0
        ]

        return recommendations

    def similar_items(self, product_id: str, n: int = 10) -> List[Tuple[str, float]]:
        """Find items similar to the given product using item-based CF."""
        if self.user_item_matrix is None or product_id not in self.item_ids:
            return []

        item_idx_map = {iid: i for i, iid in enumerate(self.item_ids)}
        p_idx = item_idx_map[product_id]

        # Item similarity via transposed matrix
        item_matrix = self.user_item_matrix.T
        item_sim = cosine_similarity(item_matrix)

        item_similarities = item_sim[p_idx].copy()
        item_similarities[p_idx] = 0  # Exclude self

        top_indices = np.argsort(item_similarities)[::-1][:n]
        return [
            (self.item_ids[i], float(item_similarities[i]))
            for i in top_indices
            if item_similarities[i] > 0
        ]

    def _fallback_popular(self) -> List[Tuple[str, float]]:
        """Return empty list when model data is insufficient."""
        return []


# Global model instance (re-trained by background job)
_model_instance: Optional[CollaborativeFilter] = None

def get_model() -> CollaborativeFilter:
    global _model_instance
    if _model_instance is None:
        _model_instance = CollaborativeFilter()
    return _model_instance

def set_model(model: CollaborativeFilter):
    global _model_instance
    _model_instance = model
