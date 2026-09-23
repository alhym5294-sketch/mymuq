"""
SQL Security Utilities
Safe SQL query construction and validation
"""

import re
from django.db import connection
from django.core.exceptions import ValidationError


class SQLValidator:
    """Validate and sanitize SQL identifiers to prevent injection"""
    
    # Safe pattern for table and column names (alphanumeric, underscore, no spaces)
    SAFE_IDENTIFIER_PATTERN = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')
    
    @staticmethod
    def validate_identifier(identifier, context="identifier"):
        """
        Validate SQL identifier (table name, column name, etc.)
        
        Args:
            identifier: The identifier to validate
            context: Context for error messages
            
        Returns:
            str: The validated identifier
            
        Raises:
            ValidationError: If identifier is unsafe
        """
        if not identifier:
            raise ValidationError(f"{context} cannot be empty")
        
        if not isinstance(identifier, str):
            raise ValidationError(f"{context} must be a string")
        
        if not SQLValidator.SAFE_IDENTIFIER_PATTERN.match(identifier):
            raise ValidationError(
                f"Unsafe {context}: '{identifier}'. "
                f"Only alphanumeric characters and underscores are allowed."
            )
        
        # Check for SQL keywords
        SQL_KEYWORDS = {
            'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER',
            'TRUNCATE', 'UNION', 'WHERE', 'FROM', 'JOIN', 'INNER', 'LEFT', 'RIGHT',
            'OUTER', 'GROUP', 'ORDER', 'BY', 'HAVING', 'LIMIT', 'OFFSET', 'AND',
            'OR', 'NOT', 'IN', 'IS', 'NULL', 'TRUE', 'FALSE', 'LIKE', 'BETWEEN'
        }
        
        if identifier.upper() in SQL_KEYWORDS:
            raise ValidationError(
                f"{context} cannot be a SQL keyword: '{identifier}'"
            )
        
        return identifier
    
    @staticmethod
    def validate_table_name(table_name):
        """Validate table name with additional checks"""
        validated = SQLValidator.validate_identifier(table_name, "table name")
        
        # Additional table-specific validation
        if len(validated) > 63:  # PostgreSQL limit
            raise ValidationError(f"Table name too long: {len(validated)} characters")
        
        return validated
    
    @staticmethod
    def validate_column_name(column_name):
        """Validate column name"""
        return SQLValidator.validate_identifier(column_name, "column name")
    
    @staticmethod
    def validate_sql_query(query, allow_select_only=True):
        """
        Validate SQL query for safety
        
        Args:
            query: SQL query to validate
            allow_select_only: If True, only allow SELECT queries
            
        Returns:
            bool: True if safe
            
        Raises:
            ValidationError: If query is unsafe
        """
        if not query or not isinstance(query, str):
            raise ValidationError("Query must be a non-empty string")
        
        query_upper = query.upper().strip()
        
        if allow_select_only:
            if not query_upper.startswith('SELECT'):
                raise ValidationError("Only SELECT queries are allowed")
        
        # Check for dangerous patterns
        dangerous_patterns = [
            r';\s*(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE)',
            r'--\s*(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE)',
            r'/\*.*?\*/.*?(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE)',
            r'UNION\s+ALL\s+SELECT',
            r'OR\s+1\s*=\s*1',
            r'AND\s+1\s*=\s*1',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, query_upper, re.IGNORECASE):
                raise ValidationError(f"Query contains dangerous pattern: {pattern}")
        
        return True


class SafeSQLExecutor:
    """Execute SQL queries safely with validation"""
    
    @staticmethod
    def execute_safe_query(query, params=None):
        """
        Execute a parameterized query safely
        
        Args:
            query: SQL query with placeholders (%s)
            params: Query parameters
            
        Returns:
            Query results
        """
        if params is None:
            params = []
        
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    
    @staticmethod
    def execute_safe_select(table_name, columns='*', where_clause=None, params=None):
        """
        Execute a safe SELECT query with validated table name
        
        Args:
            table_name: Table name (will be validated)
            columns: Columns to select (default: *)
            where_clause: WHERE clause (optional)
            params: Parameters for WHERE clause
            
        Returns:
            Query results
        """
        table_name = SQLValidator.validate_table_name(table_name)
        
        if columns == '*':
            query = f"SELECT * FROM {table_name}"
        else:
            # Validate column names
            if isinstance(columns, str):
                columns = [col.strip() for col in columns.split(',')]
            
            validated_columns = []
            for col in columns:
                validated_columns.append(SQLValidator.validate_column_name(col))
            
            query = f"SELECT {', '.join(validated_columns)} FROM {table_name}"
        
        if where_clause:
            query += f" WHERE {where_clause}"
        
        return SafeSQLExecutor.execute_safe_query(query, params or [])
    
    @staticmethod
    def get_table_info(table_name):
        """
        Get table information safely
        
        Args:
            table_name: Table name to query
            
        Returns:
            dict: Table information
        """
        table_name = SQLValidator.validate_table_name(table_name)
        
        if connection.vendor == 'postgresql':
            query = """
                SELECT 
                    column_name,
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns
                WHERE table_name = %s
                ORDER BY ordinal_position
            """
            results = SafeSQLExecutor.execute_safe_query(query, [table_name])
            
            return {
                'columns': [
                    {
                        'name': row[0],
                        'type': row[1],
                        'nullable': row[2] == 'YES',
                        'default': row[3]
                    }
                    for row in results
                ]
            }
        else:
            # SQLite fallback
            query = f"PRAGMA table_info({table_name})"
            results = SafeSQLExecutor.execute_safe_query(query)
            
            return {
                'columns': [
                    {
                        'name': row[1],
                        'type': row[2],
                        'nullable': not row[3],
                        'default': row[4]
                    }
                    for row in results
                ]
            }


def safe_format_sql(template, **kwargs):
    """
    Safely format SQL template with validated identifiers
    
    Args:
        template: SQL template with {table}, {column} placeholders
        **kwargs: Identifier values
        
    Returns:
        str: Formatted SQL query
        
    Example:
        safe_format_sql("SELECT * FROM {table}", table="users")
    """
    validated_kwargs = {}
    
    for key, value in kwargs.items():
        if key.endswith('_table'):
            validated_kwargs[key] = SQLValidator.validate_table_name(value)
        elif key.endswith('_column') or key.endswith('_col'):
            validated_kwargs[key] = SQLValidator.validate_column_name(value)
        else:
            # Default to identifier validation
            validated_kwargs[key] = SQLValidator.validate_identifier(value, key)
    
    return template.format(**validated_kwargs)