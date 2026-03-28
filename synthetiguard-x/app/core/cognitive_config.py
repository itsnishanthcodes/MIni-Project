# Advanced Configuration for Cognitive Synthetic Data Engine

from enum import Enum
from typing import Dict, List, Tuple
from dataclasses import dataclass, field
import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# ENUMS FOR STRATEGY DECISION
# ============================================================================

class DatasetSize(str, Enum):
    SMALL = "small"        # < 1000 rows
    MEDIUM = "medium"      # 1000 - 100000 rows
    LARGE = "large"        # > 100000 rows


class CorrelationLevel(str, Enum):
    WEAK = "weak"          # avg |r| < 0.3
    MODERATE = "moderate"  # 0.3 <= avg |r| <= 0.6
    STRONG = "strong"      # avg |r| > 0.6


class NoiseLevel(str, Enum):
    LOW = "low"            # entropy < 0.3
    MODERATE = "moderate"  # 0.3 <= entropy <= 0.7
    HIGH = "high"          # entropy > 0.7


class StrategyType(str, Enum):
    CTGAN = "ctgan"
    BOOTSTRAP = "bootstrap"
    STATISTICAL = "statistical"
    HYBRID = "hybrid"
    RULE_BASED = "rule_based"


class DataClassification(str, Enum):
    CLASSIFICATION = "classification"
    REGRESSION = "regression"
    TIMESERIES = "timeseries"
    HETEROGENEOUS = "heterogeneous"
    TABULAR = "tabular"


# ============================================================================
# CONFIGURATION DATACLASSES
# ============================================================================

@dataclass
class CTGANConfig:
    """Configuration for CTGAN generation engine."""
    epochs: int = 500
    batch_size: int = 500
    log_frequency: int = 50
    verbose: bool = False
    enforce_min_max: bool = True
    enforce_monotonic: bool = True
    detect_derived: bool = True
    
    # Training parameters
    learning_rate: float = 1e-3
    weight_decay: float = 1e-6
    
    # Constraint parameters
    constraint_strictness: float = 1.0  # 0.5 (relaxed) to 2.0 (strict)
    mode_collapse_threshold: float = 0.35  # % columns affected


@dataclass
class StatisticalConfig:
    """Configuration for statistical sampling generation."""
    resampling_method: str = "kde"  # 'kde', 'bootstrap', 'nearest_neighbor'
    noise_injection: float = 0.05  # 5% noise
    stratification: bool = True
    preserve_distributions: bool = True


@dataclass
class ValidationConfig:
    """Configuration for validation engine."""
    ks_threshold: float = 0.35
    correlation_threshold: float = 0.25
    constraint_threshold: float = 0.20
    ml_utility_threshold: float = 0.20
    anomaly_threshold: float = 0.10
    outlier_threshold: float = 0.10
    
    # Component weights in DRS
    weights: Dict[str, float] = field(default_factory=lambda: {
        "ks_component": 0.35,
        "correlation_component": 0.25,
        "constraint_component": 0.20,
        "ml_component": 0.20,
        "anomaly_component": 0.10,
        "outlier_component": 0.10,
    })
    
    # Weak column detection
    correlation_loss_threshold: float = 0.45
    outlier_gap_threshold: float = 0.15
    ks_p_value_threshold: float = 0.05
    
    # DRS configuration
    drs_acceptance_threshold: float = 70.0
    drs_improvement_threshold: float = 5.0  # For retry decision


@dataclass
class StrategyDecision:
    """Result of strategy selection."""
    primary_engine: StrategyType
    secondary_engine: StrategyType = StrategyType.BOOTSTRAP
    ctgan_config: CTGANConfig = field(default_factory=CTGANConfig)
    statistical_config: StatisticalConfig = field(default_factory=StatisticalConfig)
    validation_config: ValidationConfig = field(default_factory=ValidationConfig)
    
    retrain_on_failure: bool = True
    max_retries: int = 1
    
    reason: str = ""  # Why this strategy was selected
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "primary_engine": self.primary_engine.value,
            "secondary_engine": self.secondary_engine.value,
            "reason": self.reason,
            "ctgan_config": self.ctgan_config.__dict__,
            "statistical_config": self.statistical_config.__dict__,
            "retrain_on_failure": self.retrain_on_failure,
        }


# ============================================================================
# STRATEGY DECISION ENGINE
# ============================================================================

class StrategySelector:
    """Intelligent strategy selection based on dataset profile."""
    
    @staticmethod
    def classify_dataset_size(row_count: int) -> DatasetSize:
        """Classify dataset by row count."""
        if row_count < 1000:
            return DatasetSize.SMALL
        elif row_count < 100000:
            return DatasetSize.MEDIUM
        else:
            return DatasetSize.LARGE
    
    @staticmethod
    def classify_correlation_level(correlation_matrix: Dict[Tuple[str, str], float]) -> CorrelationLevel:
        """Classify correlation strength."""
        if not correlation_matrix:
            return CorrelationLevel.WEAK
        
        abs_correlations = [abs(v) for v in correlation_matrix.values()]
        avg_correlation = sum(abs_correlations) / len(abs_correlations) if abs_correlations else 0
        
        if avg_correlation < 0.3:
            return CorrelationLevel.WEAK
        elif avg_correlation <= 0.6:
            return CorrelationLevel.MODERATE
        else:
            return CorrelationLevel.STRONG
    
    @staticmethod
    def classify_noise_level(noise_measure: float) -> NoiseLevel:
        """Classify noise level (0-1 scale where 1 is highest noise)."""
        if noise_measure < 0.3:
            return NoiseLevel.LOW
        elif noise_measure <= 0.7:
            return NoiseLevel.MODERATE
        else:
            return NoiseLevel.HIGH
    
    @classmethod
    def select_strategy(
        cls,
        profile: Dict,
        previous_verdict: str = None,
        previous_drs: float = None,
    ) -> StrategyDecision:
        """
        Select optimal generation strategy based on comprehensive profile.
        
        Args:
            profile: Dataset profile with metadata
            previous_verdict: ACCEPT/REJECT from prior attempt
            previous_drs: Previous DRS score for comparison
        
        Returns:
            StrategyDecision with configuration
        """
        row_count = profile.get("row_count", 0)
        density = profile.get("density", 0.5)
        cardinality = profile.get("cardinality", {})
        correlations = profile.get("correlations", {})
        noise_level_value = profile.get("noise_level", 0.5)
        temporal_features = profile.get("temporal_features", [])
        data_types = profile.get("data_types", {})
        
        # Classifications
        size_class = cls.classify_dataset_size(row_count)
        corr_class = cls.classify_correlation_level(correlations)
        noise_class = cls.classify_noise_level(noise_level_value)
        
        # Count data type distribution
        categorical_cols = sum(1 for t in data_types.values() if t == "categorical")
        numerical_cols = sum(1 for t in data_types.values() if t == "numerical")
        
        reason_parts = [
            f"Dataset size: {size_class.value}",
            f"Correlations: {corr_class.value}",
            f"Noise: {noise_class.value}",
        ]
        
        # ====================================================================
        # DECISION LOGIC BY SIZE
        # ====================================================================
        
        if size_class == DatasetSize.SMALL:
            # Small dataset: Bootstrap + noise
            if corr_class == CorrelationLevel.STRONG:
                strategy = StrategyType.HYBRID  # Preserve relationships
                reason_parts.append("Selected HYBRID for small dataset with strong correlations")
            else:
                strategy = StrategyType.BOOTSTRAP  # Simpler method
                reason_parts.append("Selected BOOTSTRAP for small dataset")
        
        elif size_class == DatasetSize.MEDIUM:
            # Medium dataset: Balance between complexity and quality
            if corr_class == CorrelationLevel.STRONG:
                strategy = StrategyType.HYBRID  # Constraint-aware
                reason_parts.append("Selected HYBRID for strong correlations")
            elif categorical_cols > numerical_cols:
                strategy = StrategyType.RULE_BASED  # Categorical-focused
                reason_parts.append("Selected RULE_BASED for categorical-dominant data")
            else:
                strategy = StrategyType.CTGAN  # Standard approach
                reason_parts.append("Selected CTGAN for balanced medium dataset")
        
        else:  # LARGE
            # Large dataset: Use CTGAN by default
            strategy = StrategyType.CTGAN
            reason_parts.append("Selected CTGAN for large dataset")
        
        # ====================================================================
        # ADAPTIVE ADJUSTMENT FOR FAILURES
        # ====================================================================
        
        if previous_verdict == "REJECT":
            reason_parts.append("Adjusting strategy after REJECT verdict")
            
            # Make strategy more conservative
            if strategy == StrategyType.CTGAN:
                # Add more constraints
                strategy = StrategyType.HYBRID
                reason_parts.append("Escalated to HYBRID with stricter constraints")
            elif strategy == StrategyType.BOOTSTRAP:
                # Keep simpler but increase validation
                reason_parts.append("Staying with BOOTSTRAP, increasing validation strictness")
        
        # ====================================================================
        # CONFIGURATION ADJUSTMENTS
        # ====================================================================
        
        ctgan_cfg = CTGANConfig()
        stat_cfg = StatisticalConfig()
        val_cfg = ValidationConfig()
        
        # Adjust constraint strictness based on noise
        if noise_class == NoiseLevel.LOW:
            ctgan_cfg.constraint_strictness = 1.5  # Stricter
        elif noise_class == NoiseLevel.HIGH:
            ctgan_cfg.constraint_strictness = 0.5  # Relaxed
        
        # Adjust retrain strategy
        retrain_on_failure = strategy != StrategyType.BOOTSTRAP
        max_retries = 1 if previous_verdict == "REJECT" else 1
        
        decision = StrategyDecision(
            primary_engine=strategy,
            secondary_engine=StrategyType.BOOTSTRAP,  # Always have fallback
            ctgan_config=ctgan_cfg,
            statistical_config=stat_cfg,
            validation_config=val_cfg,
            retrain_on_failure=retrain_on_failure,
            max_retries=max_retries,
            reason=" → ".join(reason_parts),
        )
        
        return decision


# ============================================================================
# GLOBAL CONFIGURATION
# ============================================================================

@dataclass
class CognitiveEngineConfig:
    """Global configuration for the Cognitive Synthetic Data Engine."""
    
    # API Configuration
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", 8000))
    api_workers: int = int(os.getenv("API_WORKERS", 4))
    
    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./artifacts/synthesis.db")
    
    # LLM Configuration
    llm_provider: str = os.getenv("LLM_PROVIDER", "groq")
    llm_model: str = os.getenv("LLM_MODEL", "mixtral-8x7b-32768")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    
    # Memory System
    memory_index_path: str = os.getenv("MEMORY_INDEX_PATH", "./artifacts/memory_index.faiss")
    memory_retrieval_k: int = 5
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_verbose: bool = os.getenv("VERBOSE", "false").lower() == "true"
    
    # CORS
    cors_origins: List[str] = field(default_factory=lambda: 
        os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    )
    
    # Validation defaults
    drs_acceptance_threshold: float = 70.0
    require_critic_approval: bool = True
    enable_adaptive_retry: bool = True
    
    # Timeouts
    generation_timeout_seconds: int = 600
    validation_timeout_seconds: int = 300
    
    @staticmethod
    def from_env() -> 'CognitiveEngineConfig':
        """Load configuration from environment variables."""
        return CognitiveEngineConfig()


# ============================================================================
# EXPORT
# ============================================================================

__all__ = [
    "DatasetSize",
    "CorrelationLevel",
    "NoiseLevel",
    "StrategyType",
    "DataClassification",
    "CTGANConfig",
    "StatisticalConfig",
    "ValidationConfig",
    "StrategyDecision",
    "StrategySelector",
    "CognitiveEngineConfig",
]
