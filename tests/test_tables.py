from yantraproof.tables import table_row_chunks

DOC = """# Title

## 2. Specifications

| Item | Value |
|---|---|
| **Hydraulic oil** | ISO VG 46 |
| Tank capacity | 600 litres |

Text after the table.

### 2.1 Limits

| Condition | Oil temperature |
|:---|---:|
| Trip | 65 °C |
"""


def test_each_table_row_becomes_a_chunk_with_column_names_and_section_heading() -> None:
    rows = table_row_chunks(DOC)
    assert rows == [
        ("2. Specifications › table row: Hydraulic oil", "Item: Hydraulic oil; Value: ISO VG 46"),
        ("2. Specifications › table row: Tank capacity", "Item: Tank capacity; Value: 600 litres"),
        ("2. Specifications › 2.1 Limits › table row: Trip", "Condition: Trip; Oil temperature: 65 °C"),
    ]


def test_text_without_tables_gives_no_rows() -> None:
    assert table_row_chunks("# T\n\n## 1. Scope\n\nA | B in prose is not a table.\n") == []
