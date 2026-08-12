import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

def get_summary_statistics(df):
    """Get summary statistics for numeric columns"""
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.empty:
        return {}
    
    stats = {}
    for col in numeric_df.columns:
        stats[col] = {
            'count': int(numeric_df[col].count()),
            'mean': float(numeric_df[col].mean()),
            'std': float(numeric_df[col].std()),
            'min': float(numeric_df[col].min()),
            '25%': float(numeric_df[col].quantile(0.25)),
            '50%': float(numeric_df[col].median()),
            '75%': float(numeric_df[col].quantile(0.75)),
            'max': float(numeric_df[col].max())
        }
    return stats

def get_correlation_matrix(df):
    """Get correlation matrix for numeric columns"""
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.empty:
        return {}
    
    return numeric_df.corr().to_dict()

def get_value_counts(df, column, top_n=10):
    """Get value counts for a categorical column"""
    if column not in df.columns:
        return {}
    
    return df[column].value_counts().head(top_n).to_dict()

def detect_outliers(df, column, method='iqr'):
    """Detect outliers in a column"""
    if column not in df.columns:
        return []
    
    data = df[column].dropna()
    if len(data) == 0:
        return []
    
    if method == 'iqr':
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        outliers = data[(data < lower_bound) | (data > upper_bound)]
    
    elif method == 'zscore':
        z_scores = np.abs((data - data.mean()) / data.std())
        outliers = data[z_scores > 3]
    
    else:
        return []
    
    return outliers.tolist()