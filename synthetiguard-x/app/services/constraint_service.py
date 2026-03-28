"""
Dynamic Constraint Generation and Execution Engine for Synthetic Data.

This service automatically discovers, validates, and enforces constraints on synthetic data.
Constraints are discovered using LLM analysis of real data patterns and are applied both
pre-generation (as hints) and post-generation (as hard enforcement).

Key Features:
1. Automatic constraint discovery from data + statistics
2. LLM-based (Ollama/OpenAI) pattern recognition
3. Multi-layer constraint execution (clipping, rounding, validation)
4. Constraint violation detection and DRS penalties
5. Fully generalizable - works with ANY dataset schema
6. Human-reviewable and editable constraint JSON
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

from app.core.config import get_settings

logger = logging.getLogger(__name__)


# ============================================================================
# CONSTRAINT DATA MODELS
# ============================================================================


class ConstraintType(str, Enum):
    """Types of constraints the system can discover and enforce."""

    RANGE = "range"  # min/max bounds
    TYPE = "type"  # data type (int, float, categorical, date)
    UNIQUE = "unique"  # uniqueness constraint
    REGEX = "regex"  # pattern matching
    RELATIONSHIP = "relationship"  # correlation/dependency
    LOGICAL = "logical"  # business rules (IF-THEN-ELSE)
    CATEGORICAL = "categorical"  # allowed values
    DOMAIN = "domain"  # domain-specific rules
    TEMPORAL = "temporal"  # time-based constraints


class ConstraintSeverity(str, Enum):
    """How strictly to enforce constraints."""

    HARD = "hard"  # Must enforce - violations are errors
    SOFT = "soft"  # Prefer to enforce - violations reduce DRS
    WARNING = "warning"  # Log violations but don't fail


@dataclass
class Constraint:
    """Single constraint on a column or relationship."""

    name: str
    type: ConstraintType
    severity: ConstraintSeverity = ConstraintSeverity.HARD
    columns: list[str] = field(default_factory=list)
    description: str = ""
    params: dict[str, Any] = field(default_factory=dict)
    source: str = "auto"  # "auto", "llm", "human"
    confidence: float = 0.8  # 0.0-1.0 for LLM-discovered constraints

    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "name": self.name,
            "type": self.type.value,
            "severity": self.severity.value,
            "columns": self.columns,
            "description": self.description,
            "params": self.params,
            "source": self.source,
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Constraint:
        """Load from dict."""
        return cls(
            name=data["name"],
            type=ConstraintType(data["type"]),
            severity=ConstraintSeverity(data.get("severity", "hard")),
            columns=data.get("columns", []),
            description=data.get("description", ""),
            params=data.get("params", {}),
            source=data.get("source", "auto"),
            confidence=data.get("confidence", 0.8),
        )


@dataclass
class ConstraintSet:
    """Collection of constraints for a dataset."""

    dataset_name: str
    constraints: list[Constraint] = field(default_factory=list)
    schema_hash: str = ""  # Hash of original schema for validation
    created_at: str = ""
    llm_model: str = ""
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "dataset_name": self.dataset_name,
            "constraints": [c.to_dict() for c in self.constraints],
            "schema_hash": self.schema_hash,
            "created_at": self.created_at,
            "llm_model": self.llm_model,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ConstraintSet:
        return cls(
            dataset_name=data["dataset_name"],
            constraints=[Constraint.from_dict(c) for c in data.get("constraints", [])],
            schema_hash=data.get("schema_hash", ""),
            created_at=data.get("created_at", ""),
            llm_model=data.get("llm_model", ""),
            notes=data.get("notes", ""),
        )


@dataclass
class ConstraintViolation:
    """Details of a constraint violation."""

    constraint_name: str
    column: str
    violation_count: int
    violation_rate: float  # 0.0-1.0
    severity: ConstraintSeverity
    details: str = ""
    sample_values: list[Any] = field(default_factory=list)


# ============================================================================
# LLM INTEGRATION
# ============================================================================


class LLMProvider:
    """Abstract LLM interface with support for Groq and OpenAI."""

    def query(self, prompt: str) -> str:
        """Send prompt to LLM and get response."""
        raise NotImplementedError

    @staticmethod
    def create(provider: str = "groq", model: str = "", api_key: str = "") -> LLMProvider:
        """Factory to create appropriate LLM provider."""
        if provider.lower() == "openai":
            return OpenAIProvider(model, api_key)
        elif provider.lower() == "groq":
            return GroqProvider(model, api_key)
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")


class GroqProvider(LLMProvider):
    """Groq API integration."""

    def __init__(self, model: str = "mixtral-8x7b-32768", api_key: str = ""):
        self.model = model
        self.api_key = api_key or getattr(get_settings(), 'groq_api_key', "")

    def query(self, prompt: str) -> str:
        """Query Groq API."""
        try:
            from groq import Groq

            client = Groq(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2000,
            )
            return response.choices[0].message.content
        except ImportError:
            logger.warning("groq library not installed")
            return ""
        except Exception as e:
            logger.error(f"Groq query failed: {e}")
            return ""


class OpenAIProvider(LLMProvider):
    """OpenAI API integration."""

    def __init__(self, model: str = "gpt-4", api_key: str = ""):
        self.model = model
        self.api_key = api_key or get_settings().openai_api_key

    def query(self, prompt: str) -> str:
        """Query OpenAI API."""
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2000,
            )
            return response.choices[0].message.content
        except ImportError:
            logger.warning("openai library not installed")
            return ""
        except Exception as e:
            logger.error(f"OpenAI query failed: {e}")
            return ""


# ============================================================================
# CONSTRAINT DISCOVERY ENGINE
# ============================================================================


class ConstraintDiscoverer:
    """Discovers constraints from data using LLM and statistical analysis."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm = llm_provider
        self.settings = get_settings()

    def discover(self, df: pd.DataFrame, sample_rows: int = 5) -> ConstraintSet:
        """Discover all constraints from a dataset."""
        logger.info(f"Discovering constraints for dataset with shape {df.shape}")

        constraint_set = ConstraintSet(
            dataset_name=getattr(df, "name", "unknown"),
            created_at=pd.Timestamp.now().isoformat(),
            llm_model=self.llm.__class__.__name__ if self.llm else "none",
        )

        # Phase 1: Statistical constraints
        self._discover_statistical_constraints(df, constraint_set)

        # Phase 2: LLM-based constraints (if available)
        if self.llm:
            self._discover_llm_constraints(df, constraint_set, sample_rows)

        logger.info(f"Discovered {len(constraint_set.constraints)} constraints")
        return constraint_set

    def _discover_statistical_constraints(self, df: pd.DataFrame, constraint_set: ConstraintSet) -> None:
        """Discover constraints from data statistics."""

        for col in df.columns:
            series = df[col]
            dtype = series.dtype

            # Type constraint
            if pd.api.types.is_integer_dtype(dtype):
                col_type = "integer"
            elif pd.api.types.is_float_dtype(dtype):
                col_type = "float"
            elif pd.api.types.is_bool_dtype(dtype):
                col_type = "boolean"
            else:
                col_type = "categorical"

            constraint_set.constraints.append(
                Constraint(
                    name=f"type_{col}",
                    type=ConstraintType.TYPE,
                    severity=ConstraintSeverity.HARD,
                    columns=[col],
                    description=f"Column {col} should be {col_type}",
                    params={"type": col_type},
                    source="auto",
                    confidence=1.0,
                )
            )

            # Range constraints for numeric columns
            if pd.api.types.is_numeric_dtype(dtype):
                min_val = float(series.min())
                max_val = float(series.max())

                constraint_set.constraints.append(
                    Constraint(
                        name=f"range_{col}",
                        type=ConstraintType.RANGE,
                        severity=ConstraintSeverity.HARD,
                        columns=[col],
                        description=f"Column {col} should be between {min_val} and {max_val}",
                        params={"min": min_val, "max": max_val},
                        source="auto",
                        confidence=1.0,
                    )
                )

            # Categorical constraints
            if col_type == "categorical":
                unique_vals = series.dropna().unique().tolist()
                unique_ratio = len(unique_vals) / len(series)

                if unique_ratio < 0.1:  # Low cardinality
                    constraint_set.constraints.append(
                        Constraint(
                            name=f"categorical_{col}",
                            type=ConstraintType.CATEGORICAL,
                            severity=ConstraintSeverity.HARD,
                            columns=[col],
                            description=f"Column {col} can only take values: {unique_vals[:10]}",
                            params={"allowed_values": unique_vals[:100]},  # Limit for perf
                            source="auto",
                            confidence=1.0,
                        )
                    )

            # Uniqueness
            unique_ratio = series.nunique() / len(series)
            if unique_ratio > 0.95:
                constraint_set.constraints.append(
                    Constraint(
                        name=f"unique_{col}",
                        type=ConstraintType.UNIQUE,
                        severity=ConstraintSeverity.SOFT,
                        columns=[col],
                        description=f"Column {col} should have mostly unique values",
                        params={"min_unique_ratio": 0.95},
                        source="auto",
                        confidence=1.0,
                    )
                )

        # Relationship constraints
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        for i, col1 in enumerate(numeric_cols):
            for col2 in numeric_cols[i + 1 :]:
                try:
                    corr, pvalue = pearsonr(df[col1].dropna(), df[col2].dropna())
                    if abs(corr) > 0.7 and pvalue < 0.05:  # Strong correlation
                        constraint_set.constraints.append(
                            Constraint(
                                name=f"corr_{col1}_{col2}",
                                type=ConstraintType.RELATIONSHIP,
                                severity=ConstraintSeverity.SOFT,
                                columns=[col1, col2],
                                description=f"Strong correlation {corr:.2f} between {col1} and {col2}",
                                params={"correlation": float(corr), "pvalue": float(pvalue)},
                                source="auto",
                                confidence=0.9,
                            )
                        )
                except Exception as e:
                    logger.debug(f"Correlation check failed for {col1}, {col2}: {e}")

    def _discover_llm_constraints(
        self, df: pd.DataFrame, constraint_set: ConstraintSet, sample_rows: int = 5
    ) -> None:
        """Use LLM to discover business logic constraints."""
        if not self.llm:
            return

        # Prepare data summary for LLM
        sample_data = df.head(sample_rows).to_string()
        schema_info = "\n".join(
            [f"- {col}: {df[col].dtype}, unique={df[col].nunique()}, null%={df[col].isna().sum()/len(df)*100:.1f}%" for col in df.columns]
        )

        prompt = f"""Analyze this dataset and identify business logic constraints:

DATASET SCHEMA:
{schema_info}

SAMPLE DATA:
{sample_data}

Generate a JSON list of constraints with the following structure for each:
{{
    "name": "constraint_name",
    "type": "logical|domain|temporal|relationship",
    "columns": ["col1", "col2"],
    "description": "human readable",
    "rule": "business logic or pattern",
    "confidence": 0.8
}}

RULES:
1. Only generate constraints if you're confident (>75%) they're real business logic
2. Focus on relationships between columns and business domain patterns
3. Return ONLY valid JSON array, no other text

JSON Array:"""

        try:
            response = self.llm.query(prompt)
            constraints_json = self._extract_json_array(response)

            for constraint_data in constraints_json:
                try:
                    # Map LLM output to constraint types
                    constraint_type = constraint_data.get("type", "domain").lower()
                    if constraint_type not in [ct.value for ct in ConstraintType]:
                        constraint_type = "domain"

                    constraint = Constraint(
                        name=constraint_data.get("name", f"llm_{len(constraint_set.constraints)}"),
                        type=ConstraintType(constraint_type),
                        severity=ConstraintSeverity.SOFT,  # LLM discoveries are soft by default
                        columns=constraint_data.get("columns", []),
                        description=constraint_data.get("description", ""),
                        params={
                            "rule": constraint_data.get("rule", ""),
                            "llm_note": constraint_data.get("note", ""),
                        },
                        source="llm",
                        confidence=float(constraint_data.get("confidence", 0.8)),
                    )
                    constraint_set.constraints.append(constraint)
                except Exception as e:
                    logger.warning(f"Failed to parse LLM constraint: {e}")
        except Exception as e:
            logger.error(f"LLM constraint discovery failed: {e}")

    def _extract_json_array(self, text: str) -> list[dict]:
        """Extract JSON array from LLM response."""
        try:
            # Find JSON array in response
            start_idx = text.find("[")
            end_idx = text.rfind("]") + 1
            if start_idx >= 0 and end_idx > start_idx:
                json_str = text[start_idx:end_idx]
                return json.loads(json_str)
        except Exception as e:
            logger.warning(f"Failed to extract JSON from LLM response: {e}")
        return []


# ============================================================================
# CONSTRAINT EXECUTION ENGINE
# ============================================================================


class ConstraintExecutor:
    """Applies constraints to synthetic data."""

    def __init__(self):
        self.executors: dict[ConstraintType, Callable] = {
            ConstraintType.RANGE: self._execute_range,
            ConstraintType.TYPE: self._execute_type,
            ConstraintType.CATEGORICAL: self._execute_categorical,
            ConstraintType.UNIQUE: self._execute_unique,
        }

    def apply(self, df: pd.DataFrame, constraints: ConstraintSet) -> pd.DataFrame:
        """Apply all constraints to dataframe."""
        df = df.copy()
        violations = []

        for constraint in constraints.constraints:
            if constraint.severity == ConstraintSeverity.WARNING:
                continue  # Skip warnings during execution

            try:
                if constraint.type in self.executors:
                    df = self.executors[constraint.type](df, constraint)
                    logger.debug(f"Applied constraint: {constraint.name}")
            except Exception as e:
                logger.warning(f"Failed to apply constraint {constraint.name}: {e}")
                if constraint.severity == ConstraintSeverity.HARD:
                    raise

        return df

    def _execute_range(self, df: pd.DataFrame, constraint: Constraint) -> pd.DataFrame:
        """Clip values to min/max range."""
        col = constraint.columns[0]
        min_val = constraint.params.get("min")
        max_val = constraint.params.get("max")

        if min_val is not None:
            df[col] = df[col].clip(lower=min_val)
        if max_val is not None:
            df[col] = df[col].clip(upper=max_val)

        return df

    def _execute_type(self, df: pd.DataFrame, constraint: Constraint) -> pd.DataFrame:
        """Convert column to correct type."""
        col = constraint.columns[0]
        target_type = constraint.params.get("type")

        if target_type == "integer":
            df[col] = pd.to_numeric(df[col], errors="coerce").round().astype("Int64")
        elif target_type == "float":
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
        elif target_type == "categorical":
            df[col] = df[col].astype("category")

        return df

    def _execute_categorical(self, df: pd.DataFrame, constraint: Constraint) -> pd.DataFrame:
        """Restrict to allowed categories."""
        col = constraint.columns[0]
        allowed = constraint.params.get("allowed_values", [])

        # Replace disallowed values with most common allowed value
        if allowed:
            mask = ~df[col].isin(allowed)
            if mask.any():
                default_val = allowed[0]
                df.loc[mask, col] = default_val

        return df

    def _execute_unique(self, df: pd.DataFrame, constraint: Constraint) -> pd.DataFrame:
        """Enforce uniqueness where possible."""
        col = constraint.columns[0]
        # Keep unique values, drop duplicates keeping first
        duplicates = df[col].duplicated(keep=False)
        if duplicates.any():
            df = df.drop_duplicates(subset=[col], keep="first")
        return df


# ============================================================================
# CONSTRAINT VALIDATOR
# ============================================================================


class ConstraintValidator:
    """Detects constraint violations and computes penalties."""

    def validate(self, df: pd.DataFrame, constraints: ConstraintSet) -> tuple[list[ConstraintViolation], float]:
        """Check for violations and return penalty score (0-1, higher is worse)."""
        violations = []
        penalty = 0.0

        for constraint in constraints.constraints:
            try:
                violation = self._check_constraint(df, constraint)
                if violation:
                    violations.append(violation)

                    # Compute penalty based on violation rate and severity
                    if constraint.severity == ConstraintSeverity.HARD:
                        penalty += violation.violation_rate * 0.5
                    elif constraint.severity == ConstraintSeverity.SOFT:
                        penalty += violation.violation_rate * 0.2
            except Exception as e:
                logger.warning(f"Validation check failed for {constraint.name}: {e}")

        return violations, min(penalty, 1.0)

    def _check_constraint(self, df: pd.DataFrame, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check single constraint."""
        if constraint.type == ConstraintType.RANGE:
            return self._check_range(df, constraint)
        elif constraint.type == ConstraintType.TYPE:
            return self._check_type(df, constraint)
        elif constraint.type == ConstraintType.CATEGORICAL:
            return self._check_categorical(df, constraint)
        elif constraint.type == ConstraintType.UNIQUE:
            return self._check_unique(df, constraint)
        elif constraint.type == ConstraintType.RELATIONSHIP:
            return self._check_relationship(df, constraint)
        return None

    def _check_range(self, df: pd.DataFrame, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if values are within range."""
        col = constraint.columns[0]
        if col not in df.columns:
            return None

        min_val = constraint.params.get("min")
        max_val = constraint.params.get("max")

        violations = 0
        if min_val is not None:
            violations += (df[col] < min_val).sum()
        if max_val is not None:
            violations += (df[col] > max_val).sum()

        if violations == 0:
            return None

        rate = violations / len(df)
        return ConstraintViolation(
            constraint_name=constraint.name,
            column=col,
            violation_count=violations,
            violation_rate=rate,
            severity=constraint.severity,
            details=f"Values outside range [{min_val}, {max_val}]",
        )

    def _check_type(self, df: pd.DataFrame, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if column has correct type."""
        col = constraint.columns[0]
        if col not in df.columns:
            return None
        target_type = constraint.params.get("type")
        # Simple type check
        violations = 0
        if target_type == "integer" and not pd.api.types.is_integer_dtype(df[col]):
            violations = len(df)
        return None if violations == 0 else ConstraintViolation(
            constraint_name=constraint.name,
            column=col,
            violation_count=violations,
            violation_rate=1.0,
            severity=constraint.severity,
            details=f"Expected type {target_type}, got {df[col].dtype}",
        )

    def _check_categorical(self, df: pd.DataFrame, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if values are in allowed set."""
        col = constraint.columns[0]
        if col not in df.columns:
            return None

        allowed = constraint.params.get("allowed_values", [])
        violations = (~df[col].isin(allowed)).sum()

        if violations == 0:
            return None

        return ConstraintViolation(
            constraint_name=constraint.name,
            column=col,
            violation_count=violations,
            violation_rate=violations / len(df),
            severity=constraint.severity,
            details=f"Values not in allowed set",
            sample_values=df[~df[col].isin(allowed)][col].unique()[:5].tolist(),
        )

    def _check_unique(self, df: pd.DataFrame, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check uniqueness constraint."""
        col = constraint.columns[0]
        if col not in df.columns:
            return None

        duplicates = df[col].duplicated().sum()
        if duplicates == 0:
            return None

        return ConstraintViolation(
            constraint_name=constraint.name,
            column=col,
            violation_count=duplicates,
            violation_rate=duplicates / len(df),
            severity=constraint.severity,
            details=f"Duplicate values detected",
        )

    def _check_relationship(self, df: pd.DataFrame, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check relationship constraints."""
        cols = constraint.columns
        if len(cols) != 2 or any(c not in df.columns for c in cols):
            return None

        try:
            actual_corr = df[cols[0]].corr(df[cols[1]])
            expected_corr = constraint.params.get("correlation", 0.0)
            corr_diff = abs(actual_corr - expected_corr)

            if corr_diff > 0.2:  # Allow 0.2 deviation
                return ConstraintViolation(
                    constraint_name=constraint.name,
                    column=f"{cols[0]},{cols[1]}",
                    violation_count=len(df),
                    violation_rate=min(corr_diff, 1.0),
                    severity=constraint.severity,
                    details=f"Correlation {actual_corr:.2f} vs expected {expected_corr:.2f}",
                )
        except Exception:
            pass

        return None


# ============================================================================
# MAIN CONSTRAINT SERVICE
# ============================================================================


class ConstraintService:
    """Main service orchestrating constraint discovery, execution, and validation."""

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.settings = get_settings()
        self.llm = llm_provider
        self.discoverer = ConstraintDiscoverer(llm_provider)
        self.executor = ConstraintExecutor()
        self.validator = ConstraintValidator()
        self.constraint_dir = Path(self.settings.model_dir_obj) / "constraints"
        self.constraint_dir.mkdir(parents=True, exist_ok=True)

    def discover_constraints(self, df: pd.DataFrame, use_llm: bool = True) -> ConstraintSet:
        """Discover constraints from a dataset."""
        if use_llm and not self.llm:
            logger.warning("LLM requested but not configured, using statistical only")

        return self.discoverer.discover(df, sample_rows=5)

    def save_constraints(self, constraints: ConstraintSet, name: Optional[str] = None) -> Path:
        """Save constraints to JSON file."""
        filename = name or f"{constraints.dataset_name}_constraints.json"
        filepath = self.constraint_dir / filename

        with open(filepath, "w") as f:
            json.dump(constraints.to_dict(), f, indent=2)

        logger.info(f"Saved constraints to {filepath}")
        return filepath

    def load_constraints(self, filepath: Path | str) -> ConstraintSet:
        """Load constraints from JSON file."""
        with open(filepath) as f:
            data = json.load(f)
        return ConstraintSet.from_dict(data)

    def apply_constraints( self, df: pd.DataFrame, constraints: ConstraintSet, hard_only: bool = False
    ) -> pd.DataFrame:
        """Apply constraints to dataframe."""
        if hard_only:
            hard_constraints = ConstraintSet(
                dataset_name=constraints.dataset_name,
                constraints=[c for c in constraints.constraints if c.severity == ConstraintSeverity.HARD],
            )
            return self.executor.apply(df, hard_constraints)
        return self.executor.apply(df, constraints)

    def validate_constraints(
        self, df: pd.DataFrame, constraints: ConstraintSet
    ) -> dict[str, Any]:
        """Validate dataframe against constraints."""
        violations, penalty = self.validator.validate(df, constraints)

        return {
            "violations": [
                {
                    "constraint": v.constraint_name,
                    "column": v.column,
                    "count": v.violation_count,
                    "rate": v.violation_rate,
                    "severity": v.severity.value,
                    "details": v.details,
                }
                for v in violations
            ],
            "penalty": penalty,
            "total_violations": len(violations),
            "is_valid": len(violations) == 0,
        }

    def get_constraint_metadata(self, constraints: ConstraintSet) -> dict[str, Any]:
        """Get human-readable metadata about constraints."""
        return {
            "dataset": constraints.dataset_name,
            "total_constraints": len(constraints.constraints),
            "by_type": self._group_by_type(constraints),
            "by_severity": self._group_by_severity(constraints),
            "by_source": self._group_by_source(constraints),
            "avg_confidence": np.mean([c.confidence for c in constraints.constraints]),
        }

    def _group_by_type(self, constraints: ConstraintSet) -> dict[str, int]:
        """Count constraints by type."""
        result = {}
        for c in constraints.constraints:
            key = c.type.value
            result[key] = result.get(key, 0) + 1
        return result

    def _group_by_severity(self, constraints: ConstraintSet) -> dict[str, int]:
        """Count constraints by severity."""
        result = {}
        for c in constraints.constraints:
            key = c.severity.value
            result[key] = result.get(key, 0) + 1
        return result

    def _group_by_source(self, constraints: ConstraintSet) -> dict[str, int]:
        """Count constraints by source."""
        result = {}
        for c in constraints.constraints:
            key = c.source
            result[key] = result.get(key, 0) + 1
        return result
