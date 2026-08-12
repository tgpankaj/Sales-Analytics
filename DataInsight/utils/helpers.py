import os
import pandas as pd
import numpy as np
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

def allowed_file(filename, allowed_extensions):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

def get_file_size(filepath):
    """Get file size in bytes"""
    return os.path.getsize(filepath)

def format_file_size(bytes):
    """Format bytes to human readable"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes < 1024.0:
            return f"{bytes:.2f} {unit}"
        bytes /= 1024.0
    return f"{bytes:.2f} TB"

def generate_timestamp():
    """Generate timestamp string"""
    return datetime.now().strftime('%Y%m%d_%H%M%S')

def safe_filename(filename):
    """Generate safe filename with timestamp"""
    timestamp = generate_timestamp()
    name, ext = os.path.splitext(filename)
    return f"{timestamp}_{name}{ext}"

def read_csv_safe(filepath, **kwargs):
    """Safe CSV reading with error handling"""
    try:
        return pd.read_csv(filepath, **kwargs)
    except Exception as e:
        logger.error(f"CSV read error: {str(e)}")
        raise

def read_excel_safe(filepath, **kwargs):
    """Safe Excel reading with error handling"""
    try:
        return pd.read_excel(filepath, **kwargs)
    except Exception as e:
        logger.error(f"Excel read error: {str(e)}")
        raise

def get_dataframe_info(df):
    """Get comprehensive dataframe info"""
    return {
        'rows': len(df),
        'columns': len(df.columns),
        'column_names': df.columns.tolist(),
        'dtypes': df.dtypes.astype(str).to_dict(),
        'missing_values': df.isnull().sum().to_dict(),
        'duplicate_rows': df.duplicated().sum(),
        'memory_usage': df.memory_usage(deep=True).sum(),
        'shape': df.shape
    }

def get_preview(df, rows=100):
    """Get preview of dataframe"""
    preview_df = df.head(rows)
    return {
        'html': preview_df.to_html(classes='table table-striped', index=False),
        'columns': preview_df.columns.tolist(),
        'rows': len(preview_df)
    }

def clean_column_names(df):
    """Clean column names (remove spaces, special chars)"""
    df.columns = df.columns.str.strip()
    df.columns = df.columns.str.replace(' ', '_')
    df.columns = df.columns.str.replace(r'[^a-zA-Z0-9_]', '', regex=True)
    return df

def detect_date_columns(df):
    """Automatically detect date columns"""
    date_columns = []
    for col in df.columns:
        try:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                date_columns.append(col)
            else:
                # Try to convert to datetime
                pd.to_datetime(df[col], errors='raise')
                date_columns.append(col)
        except:
            pass
    return date_columns

def get_numeric_columns(df):
    """Get all numeric columns"""
    return df.select_dtypes(include=[np.number]).columns.tolist()

def get_categorical_columns(df):
    """Get all categorical columns"""
    return df.select_dtypes(include=['object', 'category']).columns.tolist()