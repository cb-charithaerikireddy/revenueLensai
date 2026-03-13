"""
Schema Loader: Loads and parses schema documentation from base_data/schema/ folder.
Provides structured schema information for agents and query validation.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Default schema directory
DEFAULT_SCHEMA_DIR = Path(__file__).parent / "data" / "base_data" / "schema"


class SchemaLoader:
    """Loads and parses schema documentation from files."""
    
    def __init__(self, schema_dir: Path | str | None = None):
        self.schema_dir = Path(schema_dir) if schema_dir else DEFAULT_SCHEMA_DIR
        self._table_schemas: dict[str, str] = {}
        self._metadata_docs: dict[str, str] = {}
        self._parsed_schemas: dict[str, dict[str, Any]] = {}
        
    def load_all(self) -> None:
        """Load all schema files from the schema directory."""
        if not self.schema_dir.exists():
            return
            
        # Load table_schema.txt (SQL CREATE statements)
        schema_file = self.schema_dir / "table_schema.txt"
        if schema_file.exists():
            self._table_schemas = self._parse_create_statements(schema_file.read_text())
        
        # Load metadata markdown files
        for md_file in self.schema_dir.glob("*_METADATA.md"):
            table_name = md_file.stem.replace("_METADATA", "").lower()
            self._metadata_docs[table_name] = md_file.read_text()
        
        # Load CSV schema notes (important - describes actual CSV structure)
        csv_notes_file = self.schema_dir / "CSV_SCHEMA_NOTES.md"
        if csv_notes_file.exists():
            self._metadata_docs["_csv_notes"] = csv_notes_file.read_text()
    
    def _parse_create_statements(self, sql_text: str) -> dict[str, str]:
        """Parse CREATE TABLE statements from SQL text."""
        tables = {}
        # Match CREATE TABLE statements
        pattern = r'create\s+table\s+(\w+)\s*\((.*?)\);'
        matches = re.findall(pattern, sql_text, re.IGNORECASE | re.DOTALL)
        for table_name, columns_text in matches:
            tables[table_name.lower()] = f"CREATE TABLE {table_name} ({columns_text});"
        return tables
    
    def get_table_ddl(self, table_name: str) -> str | None:
        """Get the CREATE TABLE statement for a table."""
        return self._table_schemas.get(table_name.lower())
    
    def get_table_metadata(self, table_name: str) -> str | None:
        """Get the detailed metadata documentation for a table."""
        return self._metadata_docs.get(table_name.lower())
    
    def get_all_table_names(self) -> list[str]:
        """Get list of all tables with schema definitions."""
        return list(self._table_schemas.keys())
    
    def get_table_columns(self, table_name: str) -> list[dict[str, str]]:
        """Extract column definitions from CREATE TABLE statement."""
        ddl = self.get_table_ddl(table_name)
        if not ddl:
            return []
        
        columns = []
        # Extract columns section
        match = re.search(r'\((.*)\)', ddl, re.DOTALL)
        if not match:
            return []
        
        columns_text = match.group(1)
        
        # Parse each column line
        for line in columns_text.split('\n'):
            line = line.strip().rstrip(',')
            if not line or line.lower().startswith(('primary', 'foreign', 'constraint', 'unique', 'index', 'create')):
                continue
            
            # Parse column: name type [null/not null] [default value]
            col_match = re.match(r'(\w+)\s+(\w+(?:\([^)]+\))?)\s*(.*)', line, re.IGNORECASE)
            if col_match:
                col_name = col_match.group(1)
                col_type = col_match.group(2)
                col_attrs = col_match.group(3)
                
                nullable = 'not null' not in col_attrs.lower()
                default = None
                default_match = re.search(r"default\s+'?([^']+)'?", col_attrs, re.IGNORECASE)
                if default_match:
                    default = default_match.group(1)
                
                columns.append({
                    'name': col_name,
                    'type': col_type,
                    'nullable': nullable,
                    'default': default
                })
        
        return columns
    
    def get_schema_summary(self) -> str:
        """Get a summary of all loaded schemas for the agent prompt."""
        lines = []
        lines.append("# DATABASE SCHEMA\n")
        
        for table_name in sorted(self._table_schemas.keys()):
            columns = self.get_table_columns(table_name)
            lines.append(f"## {table_name}")
            lines.append(f"Columns: {len(columns)}")
            
            # List key columns
            col_list = [f"  - {c['name']} ({c['type']})" for c in columns[:15]]
            lines.extend(col_list)
            if len(columns) > 15:
                lines.append(f"  ... and {len(columns) - 15} more columns")
            lines.append("")
        
        return "\n".join(lines)
    
    def get_full_schema_context(self) -> str:
        """Get complete schema context including metadata docs."""
        parts = []
        
        # Add schema summary
        parts.append(self.get_schema_summary())
        
        # Add detailed metadata for each table with documentation
        for table_name, metadata in self._metadata_docs.items():
            parts.append(f"\n---\n# Detailed Documentation: {table_name}\n")
            parts.append(metadata)
        
        return "\n".join(parts)
    
    def validate_columns_exist(self, table_name: str, column_names: list[str]) -> list[str]:
        """Check if columns exist in a table. Returns list of invalid columns."""
        columns = self.get_table_columns(table_name)
        valid_cols = {c['name'].lower() for c in columns}
        invalid = [c for c in column_names if c.lower() not in valid_cols]
        return invalid
    
    def validate_table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the schema."""
        return table_name.lower() in self._table_schemas


# Global singleton loader
_schema_loader: SchemaLoader | None = None


def get_schema_loader() -> SchemaLoader:
    """Get the global schema loader instance."""
    global _schema_loader
    if _schema_loader is None:
        _schema_loader = SchemaLoader()
        _schema_loader.load_all()
    return _schema_loader


def get_table_schema(table_name: str) -> str:
    """Get DDL and metadata for a table as formatted text."""
    loader = get_schema_loader()
    
    parts = []
    
    # Add DDL
    ddl = loader.get_table_ddl(table_name)
    if ddl:
        parts.append(f"## SQL Schema for `{table_name}`\n")
        parts.append(f"```sql\n{ddl}\n```\n")
    
    # Add metadata documentation
    metadata = loader.get_table_metadata(table_name)
    if metadata:
        parts.append(f"\n## Detailed Documentation\n")
        parts.append(metadata)
    
    if not parts:
        return f"No schema documentation found for table: {table_name}"
    
    return "\n".join(parts)


def get_all_schemas_summary() -> str:
    """Get a summary of all available schemas."""
    loader = get_schema_loader()
    return loader.get_schema_summary()


if __name__ == "__main__":
    # Test loading
    loader = get_schema_loader()
    print("Loaded tables:", loader.get_all_table_names())
    print("\n--- Schema Summary ---")
    print(loader.get_schema_summary())
    print("\n--- Subscription Histories Columns ---")
    for col in loader.get_table_columns("subscription_histories"):
        print(f"  {col['name']}: {col['type']}")
