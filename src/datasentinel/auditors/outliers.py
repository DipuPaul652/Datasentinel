"""Outlier detector for tabular data using Z-score and IQR methods."""

import pandas as pd
import numpy as np
from typing import Any
from datasentinel.models import QualityIssue, Severity, AuditConfig
from datasentinel.auditors.base import TabularAuditor, AuditResult
from datasentinel.utils.logging import logger


class OutlierDetector(TabularAuditor):
    """Detect outliers in numerical columns using Z-score or IQR method."""

    @property
    def dimension(self) -> str:
        return "outliers"

    def audit(self, dataset: Any, data: pd.DataFrame) -> AuditResult:
        issues = []
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()

        total_outliers = 0

        for col in numeric_cols:
            col_data = data[col].dropna()
            if len(col_data) < 3:
                continue

            outliers = self._detect_outliers(col_data)
            outlier_count = int(outliers.sum())

            if outlier_count > 0:
                total_outliers += outlier_count
                outlier_pct = (outlier_count / len(col_data)) * 100

                if outlier_pct >= 10:
                    severity = Severity.HIGH
                elif outlier_pct >= 5:
                    severity = Severity.MEDIUM
                else:
                    severity = Severity.LOW

                # Get example outlier values - outliers is already a boolean Series aligned with col_data
                outlier_indices = outliers[outliers].index[:5]
                example_values = col_data.loc[outlier_indices].tolist()

                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=severity,
                    target=col,
                    evidence={
                        "outlier_count": int(outlier_count),
                        "total_values": int(len(col_data)),
                        "outlier_percentage": round(outlier_pct, 2),
                        "method": self.config.outlier_method,
                        "threshold": self.config.outlier_threshold,
                        "example_outlier_values": example_values[:5] if len(example_values) > 5 else example_values,
                        "column_stats": {
                            "mean": float(col_data.mean()),
                            "std": float(col_data.std()),
                            "min": float(col_data.min()),
                            "max": float(col_data.max()),
                            "q1": float(col_data.quantile(0.25)),
                            "q3": float(col_data.quantile(0.75))
                        }
                    },
                    explanation=(
                        f"Column '{col}' contains {outlier_count} outliers "
                        f"({outlier_pct:.1f}% of {len(col_data)} non-null values) "
                        f"detected via {self.config.outlier_method.upper()} method. "
                        f"Outliers can disproportionately influence model training and statistics."
                    ),
                    remediation=(
                        f"Review outliers for data entry errors or genuine anomalies. "
                        f"Consider winsorization, removal, or robust scaling. "
                        f"Investigate if outliers represent important edge cases."
                    )
                )
                issues.append(issue)

        # Score calculation
        total_numeric_values = sum(len(data[col].dropna()) for col in numeric_cols)
        outlier_rate = (total_outliers / total_numeric_values * 100) if total_numeric_values > 0 else 0
        score = max(0.0, 100.0 - (outlier_rate * 10))

        logger.info(f"Outlier audit: {len(issues)} columns flagged, {total_outliers} total outliers, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={
                "method": self.config.outlier_method,
                "threshold": self.config.outlier_threshold,
                "total_outliers": int(total_outliers),
                "numeric_columns_analyzed": len(numeric_cols)
            }
        )

    def _detect_outliers(self, series: pd.Series) -> np.ndarray:
        """
        Detect outliers in a numeric series.

        Returns:
            Boolean array indicating outlier positions
        """
        method = self.config.outlier_method

        if method == "zscore":
            return self._zscore_outliers(series)
        elif method == "iqr":
            return self._iqr_outliers(series)
        else:
            # Default to IQR
            return self._iqr_outliers(series)

    def _zscore_outliers(self, series: pd.Series) -> pd.Series:
        """Detect outliers using Z-score method."""
        mean = series.mean()
        std = series.std()

        if std == 0:
            return pd.Series(False, index=series.index)

        z_scores = np.abs((series - mean) / std)
        return pd.Series(z_scores > self.config.outlier_threshold, index=series.index)

    def _iqr_outliers(self, series: pd.Series) -> pd.Series:
        """Detect outliers using IQR method."""
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            return pd.Series(False, index=series.index)

        lower_bound = q1 - self.config.outlier_threshold * iqr
        upper_bound = q3 + self.config.outlier_threshold * iqr

        return (series < lower_bound) | (series > upper_bound)