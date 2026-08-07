"""
Metric Correlation Analyzer
===========================
Calculates statistical correlation coefficients (Pearson/Spearman) between
varying system metric vectors to help diagnose cascade failures.
"""

from typing import List, Dict

class CorrelationAnalyzer:
    """
    Analyzes metrics correlation over a historical window.
    """
    def __init__(self):
        pass

    def calculate_pearson_correlation(self, vector_a: List[float], vector_b: List[float]) -> float:
        """
        Computes the Pearson correlation coefficient between two equal-length numerical arrays.
        """
        n = len(vector_a)
        if n != len(vector_b) or n < 2:
            return 0.0
        
        mean_a = sum(vector_a) / n
        mean_b = sum(vector_b) / n

        num = sum((vector_a[i] - mean_a) * (vector_b[i] - mean_b) for i in range(n))
        den_a = sum((vector_a[i] - mean_a) ** 2 for i in range(n))
        den_b = sum((vector_b[i] - mean_b) ** 2 for i in range(n))

        if den_a == 0 or den_b == 0:
            return 0.0

        return num / ((den_a * den_b) ** 0.5)
