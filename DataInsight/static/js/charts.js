/**
 * Charts Module JavaScript
 * Handles chart creation and management
 */

let chartCounter = 0;

// Get column names from the page
function getColumnNames() {
    const select = document.getElementById('chartX');
    if (!select) return [];
    return Array.from(select.options)
        .filter(opt => opt.value)
        .map(opt => opt.value);
}

// Check if a column is numeric
function isNumericColumn(column) {
    // This info comes from the backend via data attributes
    const numericCols = document.querySelector('[data-numeric-cols]');
    if (numericCols) {
        const cols = JSON.parse(numericCols.dataset.numericCols || '[]');
        return cols.includes(column);
    }
    return false;
}

// Create chart
async function createChart() {
    const chartType = document.getElementById('chartType').value;
    const xColumn = document.getElementById('chartX').value;
    const yColumn = document.getElementById('chartY').value;
    const colorColumn = document.getElementById('chartColor').value;
    const sizeColumn = document.getElementById('chartSize').value;
    
    // Validation
    if (!xColumn && chartType !== 'heatmap' && chartType !== 'histogram') {
        showToast('Please select at least one column', 'warning');
        return;
    }
    
    if (chartType === 'histogram' && !xColumn) {
        showToast('Please select a column for histogram', 'warning');
        return;
    }
    
    if ((chartType === 'scatter' || chartType === 'bubble') && (!xColumn || !yColumn)) {
        showToast('Please select both X and Y columns', 'warning');
        return;
    }
    
    const data = {
        chart_type: chartType,
        x_column: xColumn,
        y_column: yColumn,
        color_column: colorColumn,
        size_column: sizeColumn
    };
    
    try {
        const response = await fetch('/api/create_chart', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            const chartId = 'chart_' + (++chartCounter);
            addChartToGrid(chartId, result.chart, result.title, result.chart_type);
            showToast('Chart created successfully!', 'success');
        } else {
            showToast('Error: ' + result.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

// Add chart to grid
function addChartToGrid(chartId, chartJSON, title, chartType) {
    const grid = document.getElementById('chartsGrid');
    const noCharts = document.getElementById('noCharts');
    if (noCharts) noCharts.remove();
    
    const card = document.createElement('div');
    card.className = 'chart-card';
    card.id = 'card_' + chartId;
    
    const iconMap = {
        'bar': 'fa-chart-bar',
        'line': 'fa-chart-line',
        'pie': 'fa-chart-pie',
        'histogram': 'fa-chart-bar',
        'scatter': 'fa-circle',
        'box': 'fa-box',
        'violin': 'fa-chart-area',
        'heatmap': 'fa-table',
        'area': 'fa-chart-area',
        'bubble': 'fa-circle'
    };
    
    card.innerHTML = `
        <div class="chart-header">
            <div class="chart-title">
                <i class="fas ${iconMap[chartType] || 'fa-chart-simple'}" style="color: #3b82f6;"></i>
                ${title || 'Chart'}
            </div>
            <div class="chart-actions">
                <button class="download-btn" onclick="downloadChart('${chartId}')" title="Download as PNG">
                    <i class="fas fa-download"></i>
                </button>
                <button class="delete-btn" onclick="deleteChart('${chartId}')" title="Delete chart">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
        <div class="chart-container" id="${chartId}">
            <div class="loading"><i class="fas fa-spinner"></i> Loading chart...</div>
        </div>
    `;
    
    grid.prepend(card);
    
    // Render chart
    setTimeout(() => {
        renderChart(chartId, chartJSON);
    }, 100);
}

// Render chart using Plotly
function renderChart(chartId, chartJSON) {
    const container = document.getElementById(chartId);
    if (!container) return;
    
    try {
        const data = JSON.parse(chartJSON);
        Plotly.newPlot(container, data.data, data.layout, {responsive: true});
    } catch (error) {
        container.innerHTML = '<div style="color: #ef4444; text-align: center; padding: 40px;"><i class="fas fa-exclamation-triangle"></i> Error loading chart</div>';
        console.error('Chart render error:', error);
    }
}

// Download chart as PNG
async function downloadChart(chartId) {
    const container = document.getElementById(chartId);
    if (!container) return;
    
    try {
        const image = await Plotly.toImage(container, {format: 'png', width: 800, height: 500});
        const link = document.createElement('a');
        link.href = image;
        link.download = `chart_${chartId}.png`;
        link.click();
        showToast('Chart downloaded!', 'success');
    } catch (error) {
        showToast('Error downloading chart: ' + error.message, 'error');
    }
}

// Delete chart
function deleteChart(chartId) {
    if (!confirm('Delete this chart?')) return;
    
    const card = document.getElementById('card_' + chartId);
    if (card) {
        card.style.opacity = '0';
        card.style.transform = 'scale(0.9)';
        setTimeout(() => {
            card.remove();
            const grid = document.getElementById('chartsGrid');
            if (grid.children.length === 0) {
                grid.innerHTML = `
                    <div class="no-charts" id="noCharts">
                        <i class="fas fa-chart-pie"></i>
                        <h3>No Charts Yet</h3>
                        <p>Create your first chart using the builder above or try auto-suggest!</p>
                    </div>
                `;
            }
        }, 300);
    }
}

// Load suggestions
async function loadSuggestions() {
    try {
        const response = await fetch('/api/suggest_charts');
        const result = await response.json();
        
        if (result.success && result.suggestions.length > 0) {
            const section = document.getElementById('suggestionsSection');
            section.style.display = 'block';
            
            const chips = document.getElementById('suggestionChips');
            chips.innerHTML = '';
            
            result.suggestions.forEach((suggestion) => {
                const chip = document.createElement('span');
                chip.className = 'suggestion-chip';
                chip.textContent = suggestion.title;
                chip.onclick = () => createSuggestedChart(suggestion);
                chips.appendChild(chip);
            });
            
            showToast(`${result.suggestions.length} chart suggestions available!`, 'info');
        } else {
            showToast('No chart suggestions available. Try creating a custom chart.', 'info');
        }
    } catch (error) {
        showToast('Error loading suggestions: ' + error.message, 'error');
    }
}

// Create chart from suggestion
async function createSuggestedChart(suggestion) {
    const data = {
        chart_type: suggestion.type,
        x_column: suggestion.x_column || '',
        y_column: suggestion.y_column || '',
        color_column: suggestion.color_column || '',
        size_column: suggestion.size_column || '',
        column: suggestion.column || '',
        title: suggestion.title
    };
    
    try {
        const response = await fetch('/api/create_chart', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            const chartId = 'chart_' + (++chartCounter);
            addChartToGrid(chartId, result.chart, result.title, result.chart_type);
            showToast('Chart created from suggestion!', 'success');
        } else {
            showToast('Error: ' + result.error, 'error');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'error');
    }
}

// Show toast message
function showToast(message, type = 'info') {
    const colors = {
        success: '#10b981',
        error: '#ef4444',
        warning: '#f59e0b',
        info: '#3b82f6'
    };
    
    const toast = document.createElement('div');
    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 12px 24px;
        background: ${colors[type] || '#3b82f6'};
        color: white;
        border-radius: 10px;
        font-size: 14px;
        font-weight: 500;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 9999;
        animation: slideUp 0.3s ease;
        max-width: 400px;
    `;
    
    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };
    
    toast.textContent = (icons[type] || '') + ' ' + message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(20px)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// Toggle size field for bubble chart
document.addEventListener('DOMContentLoaded', function() {
    const chartType = document.getElementById('chartType');
    const sizeGroup = document.getElementById('sizeGroup');
    
    if (chartType && sizeGroup) {
        chartType.addEventListener('change', function() {
            if (this.value === 'bubble') {
                sizeGroup.style.display = 'block';
            } else {
                sizeGroup.style.display = 'none';
            }
        });
    }
    
    // Load Plotly
    loadPlotlyLibrary();
});

function loadPlotlyLibrary() {
    return new Promise((resolve, reject) => {
        if (typeof Plotly !== 'undefined') {
            resolve();
            return;
        }
        const script = document.createElement('script');
        script.src = 'https://cdn.plot.ly/plotly-2.27.0.min.js';
        script.onload = resolve;
        script.onerror = reject;
        document.head.appendChild(script);
    });
}

// Export functions
window.createChart = createChart;
window.loadSuggestions = loadSuggestions;
window.downloadChart = downloadChart;
window.deleteChart = deleteChart;
window.createSuggestedChart = createSuggestedChart;