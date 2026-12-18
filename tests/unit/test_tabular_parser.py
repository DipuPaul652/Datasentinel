"""Unit tests for tabular dataset parser."""

import tempfile
import pytest
import pandas as pd
from datasentinel.ingestion.tabular_parser import TabularParser


def test_csv_parser_basic():
    """Test basic CSV parsing with headers."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("id,name,value\n1,A,10\n2,B,20\n3,C,30\n")
        f.flush()

        parser = TabularParser()
        dataset, df = parser.parse(f.name)

        assert dataset.row_count == 3
        assert list(dataset.column_names) == ["id", "name", "value"]
        assert dataset.format.value == "csv"
        assert dataset.dataset_type.value == "tabular"
        assert len(df) == 3


def test_csv_parser_with_missing_values():
    """Test CSV parsing with missing values."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("id,name,value\n1,A,10\n2,,20\n3,C,\n")
        f.flush()

        parser = TabularParser()
        dataset, df = parser.parse(f.name)

        assert dataset.row_count == 3
        assert df['name'].isna().sum() == 1
        assert df['value'].isna().sum() == 1


def test_jsonl_parser_basic():
    """Test basic JSONL parsing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        f.write('{"id": 1, "name": "A", "value": 10}\n')
        f.write('{"id": 2, "name": "B", "value": 20}\n')
        f.write('{"id": 3, "name": "C", "value": 30}\n')
        f.flush()

        parser = TabularParser()
        dataset, df = parser.parse(f.name)

        assert dataset.row_count == 3
        assert dataset.format.value == "jsonl"
        assert list(df.columns) == ["id", "name", "value"]


def test_parser_chunked_reading():
    """Test chunked reading for large files."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("id,name,value\n")  # header row
        for i in range(100):
            f.write(f"{i},name_{i},{i*10}\n")
        f.flush()

        parser = TabularParser(chunk_size=25)
        dataset, df = parser.parse(f.name)

        assert dataset.row_count == 100
        assert df.shape[0] == 100


def test_parser_invalid_format():
    """Test parser raises error for unsupported format."""
    parser = TabularParser()
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("not a csv or jsonl\n")
        f.flush()

        with pytest.raises(ValueError, match="Unsupported format"):
            parser.parse(f.name)