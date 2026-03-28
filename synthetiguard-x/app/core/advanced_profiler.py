# Advanced Dataset Profiler
# Comprehensive dataset analysis for the Cognitive Synthetic Data Engine

from typing import Dict, List, Tuple, Optional, Any
import pandas as pd
import numpy as np
from scipy.stats import entropy, skew, kurtosis
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

class AdvancedProfiler:
    """Advanced dataset profiling with cognitive analysis."""
    
    @staticmethod
    def profile_dataset(df: pd.DataFrame, sample_size: int = 10000) -> Dict[str, Any]:
        """
        Create comprehensive dataset profile.
        
        Args:
            df: Input dataset
            sample_size: Sample size for analysis
        
        Returns:
            Complete profile dictionary
        """
        # Sampling if too large
        if len(df) > sample_size:
            df_sample = df.sample(n=sample_size, random_state=42)
        else:
            df_sample = df
        
        profile = {
            # Basic metadata
            "row_count": len(df),
            "column_count": len(df.columns),
            "memory_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
            "sampled": len(df) > sample_size,
            "sample_size": len(df_sample),
            
            # Completeness
            "density": 1 - (df.isnull().sum().sum() / (len(df) * len(df.columns))),
            "null_ratios": df.isnull().sum().to_dict(),
            
            # Column analysis
            "data_types": AdvancedProfiler._analyze_data_types(df_sample),
            "cardinality": AdvancedProfiler._analyze_cardinality(df_sample),
            "distributions": AdvancedProfiler._analyze_distributions(df_sample),
            
            # Correlation analysis
            "correlations": AdvancedProfiler._analyze_correlations(df_sample),
            "correlation_strength": AdvancedProfiler._measure_correlation_strength(df_sample),
            
            # Relationship detection
            "derived_columns": AdvancedProfiler._detect_derived_columns(df_sample),
            "monotonic_pairs": AdvancedProfiler._detect_monotonic_pairs(df_sample),
            
            # Noise and variability
            "noise_level": AdvancedProfiler._estimate_noise_level(df_sample),
            "entropy_scores": AdvancedProfiler._calculate_entropy_scores(df_sample),
            
            # Outliers and anomalies
            "outlier_ratio": AdvancedProfiler._detect_outliers(df_sample),
            "anomaly_patterns": AdvancedProfiler._detect_anomalies(df_sample),
            
            # Temporal features
            "temporal_features": AdvancedProfiler._detect_temporal_features(df_sample),
            
            # Statistical signatures
            "skewness_scores": AdvancedProfiler._calculate_skewness(df_sample),
            "kurtosis_scores": AdvancedProfiler._calculate_kurtosis(df_sample),
            
            # Classification hints
            "classification_features": AdvancedProfiler._identify_classification_features(df_sample),
            "potential_targets": AdvancedProfiler._identify_potential_targets(df_sample),
        }
        
        return profile
    
    @staticmethod
    def _analyze_data_types(df: pd.DataFrame) -> Dict[str, str]:
        """Classify column data types."""
        types = {}
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                types[col] = "numerical"
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                types[col] = "temporal"
            elif pd.api.types.is_bool_dtype(df[col]):
                types[col] = "boolean"
            else:
                types[col] = "categorical"
        return types
    
    @staticmethod
    def _analyze_cardinality(df: pd.DataFrame) -> Dict[str, int]:
        """Analyze unique value counts."""
        return {col: df[col].nunique() for col in df.columns}
    
    @staticmethod
    def _analyze_distributions(df: pd.DataFrame) -> Dict[str, str]:
        """Classify distribution types."""
        distributions = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            values = df[col].dropna()
            if len(values) < 2:
                distributions[col] = "insufficient_data"
                continue
            
            # Simple distribution classification
            skewness = abs(skew(values)) if len(values) > 2 else 0
            
            if skewness > 1.5:
                distributions[col] = "heavily_skewed"
            elif skewness > 0.5:
                distributions[col] = "moderately_skewed"
            elif len(df[col].unique()) < 10:
                distributions[col] = "discrete"
            else:
                distributions[col] = "approximately_normal"
        
        return distributions
    
    @staticmethod
    def _analyze_correlations(df: pd.DataFrame) -> Dict[Tuple[str, str], float]:
        """Calculate pairwise correlations."""
        numeric_df = df.select_dtypes(include=[np.number])
        if numeric_df.shape[1] < 2:
            return {}
        
        corr_matrix = numeric_df.corr()
        correlations = {}
        
        # Extract upper triangle (avoid duplicates)
        for i, col1 in enumerate(corr_matrix.columns):
            for j, col2 in enumerate(corr_matrix.columns):
                if i < j:
                    corr_val = corr_matrix.iloc[i, j]
                    if not np.isnan(corr_val):
                        correlations[(col1, col2)] = float(corr_val)
        
        return correlations
    
    @staticmethod
    def _measure_correlation_strength(df: pd.DataFrame) -> str:
        """Measure overall correlation strength."""
        correlations = list(AdvancedProfiler._analyze_correlations(df).values())
        if not correlations:
            return "weak"
        
        avg_abs_corr = np.mean([abs(c) for c in correlations])
        
        if avg_abs_corr > 0.6:
            return "strong"
        elif avg_abs_corr > 0.3:
            return "moderate"
        else:
            return "weak"
    
    @staticmethod
    def _detect_derived_columns(df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect derived columns (functional relationships)."""
        numeric_df = df.select_dtypes(include=[np.number])
        derived = []
        
        if numeric_df.shape[1] < 2:
            return derived
        
        # Check for common patterns (product, ratio, sum)
        col_names = numeric_df.columns.tolist()
        
        for i, col1 in enumerate(col_names):
            for col2 in col_names[i+1:]:
                # Check if col1 * col2 = col3
                for col3 in col_names:
                    if col3 not in [col1, col2]:
                        potential_product = numeric_df[col1] * numeric_df[col2]
                        r_squared = 1 - (np.sum((numeric_df[col3] - potential_product) ** 2) / 
                                        np.sum((numeric_df[col3] - numeric_df[col3].mean()) ** 2))
                        
                        if r_squared > 0.92:  # Strong relationship
                            derived.append({
                                "type": "product",
                                "source_columns": [col1, col2],
                                "target_column": col3,
                                "strength": float(r_squared)
                            })
        
        return derived
    
    @staticmethod
    def _detect_monotonic_pairs(df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect monotonic relationships."""
        numeric_df = df.select_dtypes(include=[np.number])
        monotonic_pairs = []
        
        if numeric_df.shape[1] < 2:
            return monotonic_pairs
        
        from scipy.stats import spearmanr
        
        for col1 in numeric_df.columns:
            for col2 in numeric_df.columns:
                if col1 < col2:  # Avoid duplicates
                    corr, p_value = spearmanr(numeric_df[col1], numeric_df[col2])
                    
                    if abs(corr) > 0.85 and p_value < 0.05:  # Strong monotonic correlation
                        monotonic_pairs.append({
                            "column1": col1,
                            "column2": col2,
                            "spearman_correlation": float(corr),
                            "direction": "positive" if corr > 0 else "negative"
                        })
        
        return monotonic_pairs
    
    @staticmethod
    def _estimate_noise_level(df: pd.DataFrame) -> float:
        """Estimate noise level (0-1 scale)."""
        numeric_df = df.select_dtypes(include=[np.number])
        
        if numeric_df.empty:
            return 0.5  # Default for non-numeric
        
        # Calculate aggregate entropy
        entropies = []
        for col in numeric_df.columns:
            # Normalize to 0-100 bins
            col_data = numeric_df[col].dropna()
            if len(col_data) > 0:
                hist, _ = np.histogram(col_data, bins=20)
                hist = hist / hist.sum()  # Normalize
                col_entropy = entropy(hist)
                entropies.append(col_entropy)
        
        if not entropies:
            return 0.5
        
        avg_entropy = np.mean(entropies)
        # Normalize entropy to 0-1 scale (max entropy for 20 bins ≈ log(20))
        return min(1.0, avg_entropy / np.log(20))
    
    @staticmethod
    def _calculate_entropy_scores(df: pd.DataFrame) -> Dict[str, float]:
        """Calculate entropy score per column."""
        scores = {}
        
        for col in df.select_dtypes(include=[np.number]).columns:
            col_data = df[col].dropna()
            if len(col_data) > 0:
                hist, _ = np.histogram(col_data, bins=20)
                hist = hist / hist.sum()
                scores[col] = float(entropy(hist))
        
        return scores
    
    @staticmethod
    def _detect_outliers(df: pd.DataFrame) -> float:
        """Detect outlier ratio using IQR method."""
        numeric_df = df.select_dtypes(include=[np.number])
        
        if numeric_df.empty:
            return 0.0
        
        outlier_counts = 0
        total_values = 0
        
        for col in numeric_df.columns:
            Q1 = numeric_df[col].quantile(0.25)
            Q3 = numeric_df[col].quantile(0.75)
            IQR = Q3 - Q1
            
            outliers = ((numeric_df[col] < Q1 - 1.5 * IQR) | 
                       (numeric_df[col] > Q3 + 1.5 * IQR)).sum()
            
            outlier_counts += outliers
            total_values += len(numeric_df[col])
        
        return float(outlier_counts / total_values) if total_values > 0 else 0.0
    
    @staticmethod
    def _detect_anomalies(df: pd.DataFrame) -> List[str]:
        """Detect anomalies in dataset."""
        anomalies = []
        
        # Check for duplicate rows
        duplicates = df.duplicated().sum()
        if duplicates > len(df) * 0.05:  # More than 5% duplicates
            anomalies.append(f"High duplicate ratio ({duplicates/len(df)*100:.1f}%)")
        
        # Check for missing data patterns
        missing_ratio = df.isnull().sum().sum() / (len(df) * len(df.columns))
        if missing_ratio > 0.3:
            anomalies.append(f"High missing data ratio ({missing_ratio*100:.1f}%)")
        
        # Check for constant columns
        constant_cols = [col for col in df.columns if df[col].nunique() == 1]
        if constant_cols:
            anomalies.append(f"Constant value columns: {constant_cols}")
        
        return anomalies
    
    @staticmethod
    def _detect_temporal_features(df: pd.DataFrame) -> List[str]:
        """Detect temporal/time-series columns."""
        temporal = []
        
        for col in df.select_dtypes(include=['datetime64']).columns:
            temporal.append(col)
        
        # Also check numeric columns that might be timestamps
        for col in df.select_dtypes(include=[np.number]).columns:
            if col.lower() in ['timestamp', 'date', 'time', 'datetime', 'epoch']:
                temporal.append(col)
        
        return temporal
    
    @staticmethod
    def _calculate_skewness(df: pd.DataFrame) -> Dict[str, float]:
        """Calculate skewness per column."""
        scores = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            col_data = df[col].dropna()
            if len(col_data) > 2:
                scores[col] = float(skew(col_data))
        return scores
    
    @staticmethod
    def _calculate_kurtosis(df: pd.DataFrame) -> Dict[str, float]:
        """Calculate kurtosis per column."""
        scores = {}
        for col in df.select_dtypes(include=[np.number]).columns:
            col_data = df[col].dropna()
            if len(col_data) > 3:
                scores[col] = float(kurtosis(col_data))
        return scores
    
    @staticmethod
    def _identify_classification_features(df: pd.DataFrame) -> List[str]:
        """Identify features that look like classification targets."""
        targets = []
        
        for col in df.columns:
            unique_ratio = df[col].nunique() / len(df)
            
            # Classification target: low unique ratio, likely to be categorical
            if 0.01 < unique_ratio < 0.5 and df[col].nunique() < 100:
                targets.append(col)
        
        return targets
    
    @staticmethod
    def _identify_potential_targets(df: pd.DataFrame) -> List[str]:
        """Identify potential target/label columns."""
        targets = []
        
        keywords = ['target', 'label', 'class', 'outcome', 'result', 'prediction']
        
        for col in df.columns:
            if any(kw in col.lower() for kw in keywords):
                targets.append(col)
        
        return targets


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

if __name__ == "__main__":
    # Example usage
    sample_data = pd.DataFrame({
        'customer_id': range(1000),
        'age': np.random.randint(18, 80, 1000),
        'tenure_months': np.random.randint(1, 120, 1000),
        'monthly_charges': np.random.uniform(20, 200, 1000),
        'total_charges': np.random.uniform(100, 10000, 1000),  # Will be detected as derived
        'churn': np.random.choice([0, 1], 1000),
    })
    
    profiler = AdvancedProfiler()
    profile = profiler.profile_dataset(sample_data)
    
    print("Dataset Profile:")
    print(f"  Row count: {profile['row_count']}")
    print(f"  Column count: {profile['column_count']}")
    print(f"  Density: {profile['density']:.2%}")
    print(f"  Noise level: {profile['noise_level']:.2f}")
    print(f"  Correlation strength: {profile['correlation_strength']}")
    print(f"\nDerived columns detected: {len(profile['derived_columns'])}")
    print(f"Monotonic pairs detected: {len(profile['monotonic_pairs'])}")
    print(f"Outlier ratio: {profile['outlier_ratio']:.2%}")
