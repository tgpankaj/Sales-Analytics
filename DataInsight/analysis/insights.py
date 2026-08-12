"""
Auto Insights Generation Module
Generates automatic insights from data
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def generate_insights(df, stats):
    """
    Generate automatic insights from the dataset
    
    Args:
        df: DataFrame
        stats: Summary statistics from stats.py
    
    Returns:
        list: List of insight strings
    """
    insights = []
    
    # 1. Dataset overview
    insights.append({
        'category': 'overview',
        'title': 'Dataset Overview',
        'description': f"Dataset contains {len(df)} rows and {len(df.columns)} columns",
        'priority': 'high',
        'icon': 'fa-database'
    })
    
    # 2. Missing values insights
    missing_cols = []
    for col, count in stats.get('missing_values', {}).items():
        if count > 0:
            percentage = (count / len(df)) * 100
            missing_cols.append((col, count, percentage))
    
    if missing_cols:
        missing_cols.sort(key=lambda x: x[1], reverse=True)
        top_missing = missing_cols[0]
        insights.append({
            'category': 'data_quality',
            'title': f'Missing Values Detected',
            'description': f"Column '{top_missing[0]}' has {top_missing[1]} missing values ({top_missing[2]:.1f}% of total)",
            'priority': 'high',
            'icon': 'fa-exclamation-triangle'
        })
    else:
        insights.append({
            'category': 'data_quality',
            'title': 'No Missing Values',
            'description': 'All columns are complete with no missing values',
            'priority': 'low',
            'icon': 'fa-check-circle'
        })
    
    # 3. Duplicate rows
    duplicates = df.duplicated().sum()
    if duplicates > 0:
        insights.append({
            'category': 'data_quality',
            'title': f'Duplicate Rows Found',
            'description': f"There are {duplicates} duplicate rows in the dataset ({duplicates/len(df)*100:.1f}%)",
            'priority': 'high',
            'icon': 'fa-copy'
        })
    
    # 4. Numeric column insights
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) > 0:
        # Find column with highest mean
        means = {col: df[col].mean() for col in numeric_cols}
        if means:
            max_col = max(means, key=means.get)
            insights.append({
                'category': 'statistics',
                'title': f'Highest Average Value',
                'description': f"'{max_col}' has the highest average value: {means[max_col]:.2f}",
                'priority': 'medium',
                'icon': 'fa-arrow-up'
            })
    
    # 5. Correlation insights
    corr_matrix = stats.get('correlation_matrix', {})
    if corr_matrix:
        high_corr = get_high_correlations_from_matrix(corr_matrix, threshold=0.7)
        if high_corr:
            col1, col2, corr_val = high_corr[0]
            insights.append({
                'category': 'correlation',
                'title': 'Strong Correlation Detected',
                'description': f"'{col1}' and '{col2}' are highly correlated (r = {corr_val:.2f})",
                'priority': 'medium',
                'icon': 'fa-link'
            })
    
    # 6. Skewness insights
    if len(numeric_cols) > 0:
        skewed_cols = []
        for col in numeric_cols:
            skew = df[col].skew()
            if abs(skew) > 1:
                skewed_cols.append((col, skew))
        
        if skewed_cols:
            skewed_cols.sort(key=lambda x: abs(x[1]), reverse=True)
            col, skew = skewed_cols[0]
            direction = "right" if skew > 0 else "left"
            insights.append({
                'category': 'distribution',
                'title': f'Skewed Distribution',
                'description': f"'{col}' is {direction}-skewed (skewness = {skew:.2f})",
                'priority': 'medium',
                'icon': 'fa-chart-bar'
            })
    
    # 7. Date column insights (if exists)
    date_cols = df.select_dtypes(include=['datetime64']).columns
    if len(date_cols) > 0:
        date_col = date_cols[0]
        min_date = df[date_col].min()
        max_date = df[date_col].max()
        date_range = (max_date - min_date).days
        insights.append({
            'category': 'temporal',
            'title': 'Date Range Detected',
            'description': f"Data covers {date_range} days from {min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}",
            'priority': 'low',
            'icon': 'fa-calendar'
        })
    
    # 8. Categorical column insights
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns
    if len(categorical_cols) > 0:
        # Find column with most unique values
        unique_counts = {col: df[col].nunique() for col in categorical_cols}
        max_col = max(unique_counts, key=unique_counts.get)
        if unique_counts[max_col] > 10:
            insights.append({
                'category': 'categorical',
                'title': f'High Cardinality Column',
                'description': f"'{max_col}' has {unique_counts[max_col]} unique values",
                'priority': 'low',
                'icon': 'fa-tags'
            })
    
    return insights

def get_high_correlations_from_matrix(corr_matrix, threshold=0.7):
    """
    Get high correlations from matrix dict
    """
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

def generate_summary_text(df, stats):
    """
    Generate a human-readable summary of the dataset
    
    Args:
        df: DataFrame
        stats: Summary statistics
    
    Returns:
        str: Human-readable summary
    """
    summary_parts = []
    
    # Overview
    summary_parts.append(f"This dataset contains {len(df)} rows and {len(df.columns)} columns.")
    
    # Data types
    numeric_count = len(df.select_dtypes(include=[np.number]).columns)
    categorical_count = len(df.select_dtypes(include=['object', 'category']).columns)
    summary_parts.append(f"It has {numeric_count} numeric columns and {categorical_count} categorical columns.")
    
    # Missing values
    missing_values = stats.get('missing_values', {})
    total_missing = sum(missing_values.values())
    if total_missing > 0:
        summary_parts.append(f"There are {total_missing} missing values in the dataset.")
    else:
        summary_parts.append("The dataset has no missing values.")
    
    # Duplicates
    duplicates = df.duplicated().sum()
    if duplicates > 0:
        summary_parts.append(f"There are {duplicates} duplicate rows.")
    
    # Date range
    date_cols = df.select_dtypes(include=['datetime64']).columns
    if len(date_cols) > 0:
        date_col = date_cols[0]
        min_date = df[date_col].min()
        max_date = df[date_col].max()
        summary_parts.append(f"The date range is from {min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}.")
    
    return " ".join(summary_parts)