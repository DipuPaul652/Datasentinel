"""Tabular dataset ingestion parser for CSV and JSONL formats."""

import pandas as pd
from pathlib import Path
from typing import Tuple, Optional
from datasentinel.models import Dataset, DatasetFormat, DatasetType
from datasentinel.utils.logging import logger


class TabularParser:
    """
    Parser for tabular datasets (CSV/JSONL) with chunked reading support.
    """

    def __init__(self, chunk_size: Optional[int] = None):
        """
        Initialize parser.

        Args:
            chunk_size: Number of rows per chunk for large files. None = read all at once.
        """
        self.chunk_size = chunk_size

    def parse(self, file_path: str) -> Tuple[Dataset, pd.DataFrame]:
        """
        Parse a tabular file and return dataset metadata and DataFrame.

        Args:
            file_path: Path to CSV or JSONL file

        Returns:
            Tuple of (Dataset metadata, full DataFrame)

        Raises:
            ValueError: If file format is unsupported
            FileNotFoundError: If file does not exist
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Determine format from extension
        suffix = path.suffix.lower()
        if suffix == ".csv":
            fmt = DatasetFormat.CSV
            df = self._read_csv(path)
        elif suffix == ".jsonl":
            fmt = DatasetFormat.JSONL
            df = self._read_jsonl(path)
        else:
            raise ValueError(f"Unsupported format: {suffix}. Supported: .csv, .jsonl")

        # Build dataset metadata
        dataset = Dataset(
            path=str(path.absolute()),
            format=fmt,
            dataset_type=DatasetType.TABULAR,
            row_count=len(df),
            column_names=list(df.columns),
            schema={col: str(dtype) for col, dtype in df.dtypes.items()}
        )

        logger.info(f"Parsed {fmt.value} file: {dataset.row_count} rows, {len(dataset.column_names)} columns")
        return dataset, df

    def _read_csv(self, path: Path) -> pd.DataFrame:
        """Read CSV file with optional chunking."""
        if self.chunk_size:
            chunks = []
            for chunk in pd.read_csv(path, chunksize=self.chunk_size):
                chunks.append(chunk)
            return pd.concat(chunks, ignore_index=True)
        return pd.read_csv(path)

    def _read_jsonl(self, path: Path) -> pd.DataFrame:
        """Read JSONL file with optional chunking."""
        if self.chunk_size:
            chunks = []
            for chunk in pd.read_json(path, lines=True, chunksize=self.chunk_size):
                chunks.append(chunk)
            return pd.concat(chunks, ignore_index=True)
        return pd.read_json(path, lines=True)


def parse_tabular(file_path: str, chunk_size: Optional[int] = None) -> Tuple[Dataset, pd.DataFrame]:
    """
    Convenience function to parse tabular data.

    Args:
        file_path: Path to CSV or JSONL file
        chunk_size: Optional chunk size for large files

    Returns:
        Tuple of (Dataset metadata, DataFrame)
    """
    parser = TabularParser(chunk_size=chunk_size)
    return parser.parse(file_path)