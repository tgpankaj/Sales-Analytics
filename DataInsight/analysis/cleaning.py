import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

def remove_duplicates(df):
    """Remove duplicate rows"""
    before = len(df)
    df = df.drop_duplicates()
    after = len(df)
    logger.info(f"Removed {before - after} duplicate rows")
    return df

def handle_missing_values(df, strategy='drop', fill_value=None):
    """
    Handle missing values
    
    Strategies:
    - 'drop': Drop rows with any missing values
    - 'fill': Fill with specified value
    - 'mean': Fill numeric columns with mean
    - 'median': Fill numeric columns with median
    - 'mode': Fill with mode
    """
    if strategy == 'drop':
        before = len(df)
        df = df.dropna()
        after = len(df)
        logger.info(f"Dropped {before - after} rows with missing values")
    
    elif strategy == 'fill' and fill_value is not None:
        df = df.fillna(fill_value)
        logger.info(f"Filled missing values with {fill_value}")
    
    elif strategy == 'mean':
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            df[col] = df[col].fillna(df[col].mean())
        logger.info("Filled missing values with column means")
    
    elif strategy == 'median':
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            df[col] = df[col].fillna(df[col].median())
        logger.info("Filled missing values with column medians")
    
    elif strategy == 'mode':
        for col in df.columns:
            mode_value = df[col].mode()
            if not mode_value.empty:
                df[col] = df[col].fillna(mode_value[0])
        logger.info("Filled missing values with column modes")
    
    return df

def clean_dataframe(df):
    """Complete data cleaning pipeline"""
    logger.info("Starting data cleaning pipeline...")
    
    # Remove duplicates
    df = remove_duplicates(df)
    
    # Handle missing values (drop rows with >50% missing)
    threshold = len(df.columns) * 0.5
    before = len(df)
    df = df.dropna(thresh=threshold)
    after = len(df)
    logger.info(f"Dropped {before - after} rows with >50% missing values")
    
    # Fill remaining missing values with mode for categorical, median for numeric
    for col in df.columns:
        if df[col].dtype == 'object':
            mode_val = df[col].mode()
            if not mode_val.empty:
                df[col] = df[col].fillna(mode_val[0])
        elif pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].median())
    
    logger.info("Data cleaning complete")
    return df
"""
Data Cleaning Module
Provides functions for cleaning and preprocessing data
"""

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

def remove_duplicates(df):
    """Remove duplicate rows"""
    before = len(df)
    df = df.drop_duplicates()
    after = len(df)
    logger.info(f"Removed {before - after} duplicate rows")
    return df, before - after

def handle_missing_values(df, strategy='drop', fill_value=None, columns=None):
    """
    Handle missing values
    
    Strategies:
    - 'drop': Drop rows with any missing values
    - 'drop_columns': Drop columns with missing values
    - 'fill': Fill with specified value
    - 'mean': Fill numeric columns with mean
    - 'median': Fill numeric columns with median
    - 'mode': Fill with mode
    - 'forward': Forward fill
    - 'backward': Backward fill
    
    Args:
        df: DataFrame
        strategy: Strategy to use
        fill_value: Value to fill with (for 'fill' strategy)
        columns: Specific columns to process (None = all columns)
    
    Returns:
        DataFrame, dict with statistics
    """
    stats = {
        'before': df.isnull().sum().sum(),
        'after': 0,
        'removed': 0,
        'strategy': strategy
    }
    
    if columns is not None:
        df_subset = df[columns]
    else:
        df_subset = df
    
    before_missing = df_subset.isnull().sum().sum()
    
    if strategy == 'drop':
        before_rows = len(df)
        df = df.dropna(subset=columns if columns else df.columns)
        after_rows = len(df)
        stats['removed'] = before_rows - after_rows
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'drop_columns':
        before_cols = len(df.columns)
        df = df.dropna(axis=1, how='any')
        stats['removed'] = before_cols - len(df.columns)
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'fill':
        if fill_value is None:
            fill_value = 0
        if columns:
            for col in columns:
                df[col] = df[col].fillna(fill_value)
        else:
            df = df.fillna(fill_value)
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'mean':
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if columns:
            numeric_cols = [c for c in numeric_cols if c in columns]
        for col in numeric_cols:
            df[col] = df[col].fillna(df[col].mean())
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'median':
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if columns:
            numeric_cols = [c for c in numeric_cols if c in columns]
        for col in numeric_cols:
            df[col] = df[col].fillna(df[col].median())
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'mode':
        if columns:
            for col in columns:
                mode_val = df[col].mode()
                if not mode_val.empty:
                    df[col] = df[col].fillna(mode_val[0])
        else:
            for col in df.columns:
                mode_val = df[col].mode()
                if not mode_val.empty:
                    df[col] = df[col].fillna(mode_val[0])
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'forward':
        df = df.fillna(method='ffill')
        stats['after'] = df.isnull().sum().sum()
        
    elif strategy == 'backward':
        df = df.fillna(method='bfill')
        stats['after'] = df.isnull().sum().sum()
    
    stats['fixed'] = stats['before'] - stats['after']
    logger.info(f"Missing values: {stats['before']} → {stats['after']} (fixed: {stats['fixed']})")
    
    return df, stats

def remove_outliers(df, column, method='iqr', threshold=1.5):
    """
    Remove outliers from a column
    
    Args:
        df: DataFrame
        column: Column name
        method: 'iqr' or 'zscore'
        threshold: Threshold for outlier detection
    
    Returns:
        DataFrame, dict with statistics
    """
    if column not in df.columns:
        return df, {'error': 'Column not found'}
    
    data = df[column].dropna()
    if len(data) == 0 or not pd.api.types.is_numeric_dtype(data):
        return df, {'error': 'Column is not numeric or empty'}
    
    before = len(df)
    removed_indices = []
    
    if method == 'iqr':
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - threshold * IQR
        upper_bound = Q3 + threshold * IQR
        removed_indices = df[(df[column] < lower_bound) | (df[column] > upper_bound)].index.tolist()
        
    elif method == 'zscore':
        z_scores = np.abs((data - data.mean()) / data.std())
        removed_indices = df[df[column].isin(data[z_scores > threshold])].index.tolist()
    
    df = df.drop(index=removed_indices)
    after = len(df)
    
    stats = {
        'removed': before - after,
        'removed_indices': removed_indices[:20],  # First 20 for preview
        'method': method,
        'threshold': threshold,
        'before': before,
        'after': after
    }
    
    logger.info(f"Removed {stats['removed']} outliers from '{column}'")
    return df, stats

def clean_column_names(df):
    """Clean column names (remove spaces, special chars)"""
    original = df.columns.tolist()
    df.columns = df.columns.str.strip()
    df.columns = df.columns.str.replace(' ', '_')
    df.columns = df.columns.str.replace(r'[^a-zA-Z0-9_]', '', regex=True)
    df.columns = df.columns.str.lower()
    
    return df, {
        'original': original,
        'new': df.columns.tolist()
    }

def standardize_text_columns(df):
    """Standardize text columns (strip whitespace, convert to lowercase)"""
    text_cols = df.select_dtypes(include=['object']).columns
    for col in text_cols:
        df[col] = df[col].str.strip()
        df[col] = df[col].str.lower()
    
    return df

def convert_to_datetime(df, column):
    """Convert column to datetime"""
    if column not in df.columns:
        return df, {'error': 'Column not found'}
    
    try:
        df[column] = pd.to_datetime(df[column])
        return df, {'success': True, 'column': column}
    except Exception as e:
        return df, {'error': str(e)}

def get_cleaning_summary(df_before, df_after):
    """Get summary of cleaning operations"""
    return {
        'rows_before': len(df_before),
        'rows_after': len(df_after),
        'rows_removed': len(df_before) - len(df_after),
        'columns_before': len(df_before.columns),
        'columns_after': len(df_after.columns),
        'missing_before': df_before.isnull().sum().sum(),
        'missing_after': df_after.isnull().sum().sum(),
        'duplicates_before': df_before.duplicated().sum(),
        'duplicates_after': df_after.duplicated().sum()
    }