"""
Chart Generation Module
Creates interactive visualizations using Plotly
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go # type: ignore
import plotly.express as px # type: ignore
from plotly.subplots import make_subplots # type: ignore
import json
import logging

logger = logging.getLogger(__name__)

def get_chart_types():
    """Return available chart types"""
    return {
        'bar': 'Bar Chart',
        'line': 'Line Chart',
        'pie': 'Pie Chart',
        'histogram': 'Histogram',
        'scatter': 'Scatter Plot',
        'box': 'Box Plot',
        'violin': 'Violin Plot',
        'heatmap': 'Heatmap',
        'area': 'Area Chart',
        'bubble': 'Bubble Chart'
    }

def create_bar_chart(df, x_column, y_column=None, title=None, color=None):
    """
    Create a bar chart
    
    Args:
        df: DataFrame
        x_column: Column for x-axis
        y_column: Column for y-axis (optional)
        title: Chart title
        color: Column for color grouping
    
    Returns:
        str: JSON string of the chart
    """
    try:
        if y_column:
            if color:
                fig = px.bar(df, x=x_column, y=y_column, color=color, 
                            title=title or f'{y_column} by {x_column}',
                            template='plotly_white')
            else:
                fig = px.bar(df, x=x_column, y=y_column,
                            title=title or f'{y_column} by {x_column}',
                            template='plotly_white')
        else:
            # Count plot
            value_counts = df[x_column].value_counts().reset_index()
            value_counts.columns = [x_column, 'count']
            fig = px.bar(value_counts, x=x_column, y='count',
                        title=title or f'Count of {x_column}',
                        template='plotly_white')
        
        fig.update_layout(
            xaxis_title=x_column,
            yaxis_title=y_column or 'Count',
            hovermode='x unified',
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Bar chart error: {str(e)}")
        return None

def create_line_chart(df, x_column, y_columns, title=None):
    """
    Create a line chart
    
    Args:
        df: DataFrame
        x_column: Column for x-axis (usually date)
        y_columns: List of columns for y-axis
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        if not isinstance(y_columns, list):
            y_columns = [y_columns]
        
        fig = go.Figure()
        
        for col in y_columns:
            fig.add_trace(go.Scatter(
                x=df[x_column],
                y=df[col],
                name=col,
                mode='lines+markers',
                line=dict(width=2),
                marker=dict(size=6)
            ))
        
        fig.update_layout(
            title=title or f'Trend Analysis',
            xaxis_title=x_column,
            yaxis_title='Value',
            template='plotly_white',
            hovermode='x unified',
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Line chart error: {str(e)}")
        return None

def create_pie_chart(df, column, title=None):
    """
    Create a pie chart
    
    Args:
        df: DataFrame
        column: Column for pie chart
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        value_counts = df[column].value_counts().reset_index()
        value_counts.columns = [column, 'count']
        
        fig = px.pie(value_counts, values='count', names=column,
                    title=title or f'Distribution of {column}',
                    template='plotly_white',
                    hole=0.3)
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(
            font=dict(size=12),
            showlegend=True
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Pie chart error: {str(e)}")
        return None

def create_histogram(df, column, bins=30, title=None):
    """
    Create a histogram
    
    Args:
        df: DataFrame
        column: Column for histogram
        bins: Number of bins
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        fig = px.histogram(df, x=column, nbins=bins,
                          title=title or f'Distribution of {column}',
                          template='plotly_white',
                          marginal='box')
        
        fig.update_layout(
            xaxis_title=column,
            yaxis_title='Frequency',
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Histogram error: {str(e)}")
        return None

def create_scatter_plot(df, x_column, y_column, color=None, size=None, title=None):
    """
    Create a scatter plot
    
    Args:
        df: DataFrame
        x_column: Column for x-axis
        y_column: Column for y-axis
        color: Column for color grouping
        size: Column for bubble size
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        fig = px.scatter(df, x=x_column, y=y_column, 
                        color=color, size=size,
                        title=title or f'{y_column} vs {x_column}',
                        template='plotly_white',
                        hover_data=df.columns)
        
        fig.update_layout(
            xaxis_title=x_column,
            yaxis_title=y_column,
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Scatter plot error: {str(e)}")
        return None

def create_box_plot(df, x_column, y_column=None, title=None):
    """
    Create a box plot
    
    Args:
        df: DataFrame
        x_column: Column for grouping
        y_column: Column for values
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        if y_column:
            fig = px.box(df, x=x_column, y=y_column,
                        title=title or f'{y_column} by {x_column}',
                        template='plotly_white',
                        points='all')
        else:
            fig = px.box(df, y=x_column,
                        title=title or f'Box Plot of {x_column}',
                        template='plotly_white',
                        points='all')
        
        fig.update_layout(
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Box plot error: {str(e)}")
        return None

def create_violin_plot(df, x_column, y_column=None, title=None):
    """
    Create a violin plot
    
    Args:
        df: DataFrame
        x_column: Column for grouping
        y_column: Column for values
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        if y_column:
            fig = px.violin(df, x=x_column, y=y_column,
                           title=title or f'{y_column} by {x_column}',
                           template='plotly_white',
                           box=True, points='all')
        else:
            fig = px.violin(df, y=x_column,
                           title=title or f'Violin Plot of {x_column}',
                           template='plotly_white',
                           box=True, points='all')
        
        fig.update_layout(
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Violin plot error: {str(e)}")
        return None

def create_heatmap(df, title=None):
    """
    Create a correlation heatmap
    
    Args:
        df: DataFrame
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        numeric_df = df.select_dtypes(include=[np.number])
        if numeric_df.empty or len(numeric_df.columns) < 2:
            return None
        
        corr = numeric_df.corr()
        
        fig = go.Figure(data=go.Heatmap(
            z=corr.values,
            x=corr.columns,
            y=corr.columns,
            colorscale='RdBu',
            zmid=0,
            text=corr.values.round(2),
            texttemplate='%{text}',
            textfont={"size": 10},
            hoverongaps=False,
            hovertemplate='%{x}<br>%{y}<br>Correlation: %{z:.2f}<extra></extra>'
        ))
        
        fig.update_layout(
            title=title or 'Correlation Heatmap',
            template='plotly_white',
            width=600,
            height=500,
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Heatmap error: {str(e)}")
        return None

def create_area_chart(df, x_column, y_columns, title=None):
    """
    Create an area chart
    
    Args:
        df: DataFrame
        x_column: Column for x-axis
        y_columns: List of columns for y-axis
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        if not isinstance(y_columns, list):
            y_columns = [y_columns]
        
        fig = go.Figure()
        
        for col in y_columns:
            fig.add_trace(go.Scatter(
                x=df[x_column],
                y=df[col],
                name=col,
                fill='tozeroy',
                mode='lines'
            ))
        
        fig.update_layout(
            title=title or f'Area Chart',
            xaxis_title=x_column,
            yaxis_title='Value',
            template='plotly_white',
            hovermode='x unified'
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Area chart error: {str(e)}")
        return None

def create_bubble_chart(df, x_column, y_column, size_column, color_column=None, title=None):
    """
    Create a bubble chart
    
    Args:
        df: DataFrame
        x_column: Column for x-axis
        y_column: Column for y-axis
        size_column: Column for bubble size
        color_column: Column for color grouping
        title: Chart title
    
    Returns:
        str: JSON string of the chart
    """
    try:
        fig = px.scatter(df, x=x_column, y=y_column, 
                        size=size_column, color=color_column,
                        title=title or f'Bubble Chart',
                        template='plotly_white',
                        hover_data=df.columns)
        
        fig.update_layout(
            xaxis_title=x_column,
            yaxis_title=y_column,
            font=dict(size=12)
        )
        
        return fig.to_json()
    except Exception as e:
        logger.error(f"Bubble chart error: {str(e)}")
        return None

def get_column_types(df):
    """
    Get column types for chart suggestions
    
    Returns:
        dict: Column types
    """
    return {
        'numeric': df.select_dtypes(include=[np.number]).columns.tolist(),
        'categorical': df.select_dtypes(include=['object', 'category']).columns.tolist(),
        'datetime': df.select_dtypes(include=['datetime64']).columns.tolist()
    }

def suggest_charts(df):
    """
    Suggest charts based on data types
    
    Returns:
        list: Suggested chart configurations
    """
    suggestions = []
    col_types = get_column_types(df)
    
    # Histogram for numeric columns
    for col in col_types['numeric'][:3]:
        suggestions.append({
            'type': 'histogram',
            'x_column': col,
            'title': f'Distribution of {col}'
        })
    
    # Bar chart for categorical columns
    for col in col_types['categorical'][:3]:
        if df[col].nunique() <= 20:  # Only for columns with reasonable unique values
            suggestions.append({
                'type': 'bar',
                'x_column': col,
                'title': f'Count of {col}'
            })
    
    # Pie chart for categorical columns
    for col in col_types['categorical'][:2]:
        if df[col].nunique() <= 10:
            suggestions.append({
                'type': 'pie',
                'column': col,
                'title': f'Distribution of {col}'
            })
    
    # Scatter plot for numeric pairs
    if len(col_types['numeric']) >= 2:
        suggestions.append({
            'type': 'scatter',
            'x_column': col_types['numeric'][0],
            'y_column': col_types['numeric'][1],
            'title': f'{col_types["numeric"][1]} vs {col_types["numeric"][0]}'
        })
    
    # Heatmap if multiple numeric columns
    if len(col_types['numeric']) >= 3:
        suggestions.append({
            'type': 'heatmap',
            'title': 'Correlation Heatmap'
        })
    
    return suggestions