"""
Statistical Analysis Module
Provides summary statistics, correlation, and distribution analysis
"""

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

def get_summary_statistics(df):
    """
    Get comprehensive summary statistics for all columns
    
    Returns:
        dict: Summary statistics for numeric and categorical columns
    """
    summary = {
        'numeric': {},
        'categorical': {},
        'overall': {}
    }
    
    # Overall info
    summary['overall'] = {
        'total_rows': int(len(df)),
        'total_columns': int(len(df.columns)),
        'memory_usage': f"{df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB",
        'numeric_columns': len(df.select_dtypes(include=[np.number]).columns),
        'categorical_columns': len(df.select_dtypes(include=['object', 'category']).columns),
        'datetime_columns': len(df.select_dtypes(include=['datetime64']).columns)
    }
    
    # Numeric columns statistics
    numeric_df = df.select_dtypes(include=[np.number])
    for col in numeric_df.columns:
        data = numeric_df[col].dropna()
        if len(data) > 0:
            summary['numeric'][col] = {
                'count': int(len(data)),
                'mean': float(data.mean()),
                'std': float(data.std()),
                'min': float(data.min()),
                '25%': float(data.quantile(0.25)),
                '50%': float(data.median()),
                '75%': float(data.quantile(0.75)),
                'max': float(data.max()),
                'range': float(data.max() - data.min()),
                'variance': float(data.var()),
                'skewness': float(data.skew()),
                'kurtosis': float(data.kurtosis()),
                'missing': int(df[col].isnull().sum())
            }
    
    # Categorical columns statistics
    categorical_df = df.select_dtypes(include=['object', 'category'])
    for col in categorical_df.columns:
        data = categorical_df[col].dropna()
        if len(data) > 0:
            value_counts = data.value_counts()
            summary['categorical'][col] = {
                'count': int(len(data)),
                'unique': int(data.nunique()),
                'top': str(value_counts.index[0]),
                'top_freq': int(value_counts.iloc[0]),
                'missing': int(df[col].isnull().sum()),
                'value_counts': value_counts.head(10).to_dict()
            }
    
    return summary

def get_correlation_matrix(df, method='pearson'):
    """
    Get correlation matrix for numeric columns
    
    Args:
        df: DataFrame
        method: 'pearson', 'spearman', or 'kendall'
    
    Returns:
        dict: Correlation matrix
    """
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.empty or len(numeric_df.columns) < 2:
        return {}
    
    corr_matrix = numeric_df.corr(method=method)
    
    # Convert to dictionary with proper types
    result = {}
    for col in corr_matrix.columns:
        result[col] = {}
        for idx in corr_matrix.index:
            result[col][idx] = float(corr_matrix.loc[idx, col]) if not pd.isna(corr_matrix.loc[idx, col]) else None
    
    return result

def get_high_correlations(corr_matrix, threshold=0.7):
    """
    Find highly correlated column pairs
    
    Args:
        corr_matrix: Correlation matrix dict
        threshold: Correlation threshold
    
    Returns:
        list: List of (col1, col2, correlation) tuples
    """
    if not corr_matrix:
        return []
    
    high_corr = []
    columns = list(corr_matrix.keys())
    
    for i in range(len(columns)):
        for j in range(i + 1, len(columns)):
            col1 = columns[i]
            col2 = columns[j]
            if col2 in corr_matrix[col1]:
                corr_val = corr_matrix[col1][col2]
                if corr_val and abs(corr_val) >= threshold:
                    high_corr.append((col1, col2, corr_val))
    
    return sorted(high_corr, key=lambda x: abs(x[2]), reverse=True)

def get_column_distribution(df, column, bins=10):
    """
    Get distribution data for a column
    
    Args:
        df: DataFrame
        column: Column name
        bins: Number of bins for histogram
    
    Returns:
        dict: Distribution data
    """
    if column not in df.columns:
        return {}
    
    data = df[column].dropna()
    
    if pd.api.types.is_numeric_dtype(data):
        # Numeric column - histogram
        hist, bin_edges = np.histogram(data, bins=bins)
        return {
            'type': 'numeric',
            'histogram': {
                'counts': hist.tolist(),
                'bin_edges': bin_edges.tolist()
            },
            'min': float(data.min()),
            'max': float(data.max()),
            'mean': float(data.mean()),
            'median': float(data.median())
        }
    else:
        # Categorical column - value counts
        value_counts = data.value_counts().head(20)
        return {
            'type': 'categorical',
            'value_counts': value_counts.to_dict(),
            'unique_count': int(data.nunique())
        }

def get_outliers(df, column, method='iqr'):
    """
    Detect outliers in a column
    
    Args:
        df: DataFrame
        column: Column name
        method: 'iqr' or 'zscore'
    
    Returns:
        dict: Outlier information
    """
    if column not in df.columns:
        return {}
    
    data = df[column].dropna()
    if len(data) == 0 or not pd.api.types.is_numeric_dtype(data):
        return {}
    
    if method == 'iqr':
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        outliers = data[(data < lower_bound) | (data > upper_bound)]
        
        return {
            'count': int(len(outliers)),
            'percentage': float(len(outliers) / len(data) * 100),
            'lower_bound': float(lower_bound),
            'upper_bound': float(upper_bound),
            'outlier_values': outliers.tolist()[:20],  # First 20 outliers
            'method': 'IQR (1.5x)'
        }
    
    elif method == 'zscore':
        z_scores = np.abs((data - data.mean()) / data.std())
        outliers = data[z_scores > 3]
        
        return {
            'count': int(len(outliers)),
            'percentage': float(len(outliers) / len(data) * 100),
            'threshold': 3.0,
            'outlier_values': outliers.tolist()[:20],
            'method': 'Z-Score (3σ)'
        }
    
    return {}