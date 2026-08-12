/**
 * Data Cleaning Module JavaScript
 * Handles all cleaning operations from the UI
 */

// Utility function to show messages
function showCleaningMessage(type, text) {
    const container = document.getElementById('messageContainer');
    if (!container) return;
    
    const successMsg = document.getElementById('successMessage');
    const errorMsg = document.getElementById('errorMessage');
    const successText = document.getElementById('successText');
    const errorText = document.getElementById('errorText');
    
    if (type === 'success') {
        if (successText) successText.textContent = text;
        if (successMsg) {
            successMsg.classList.add('show');
            successMsg.style.display = 'block';
        }
        if (errorMsg) {
            errorMsg.classList.remove('show');
            errorMsg.style.display = 'none';
        }
        setTimeout(() => {
            if (successMsg) {
                successMsg.classList.remove('show');
                successMsg.style.display = 'none';
            }
        }, 5000);
    } else {
        if (errorText) errorText.textContent = text;
        if (errorMsg) {
            errorMsg.classList.add('show');
            errorMsg.style.display = 'block';
        }
        if (successMsg) {
            successMsg.classList.remove('show');
            successMsg.style.display = 'none';
        }
        setTimeout(() => {
            if (errorMsg) {
                errorMsg.classList.remove('show');
                errorMsg.style.display = 'none';
            }
        }, 5000);
    }
}

// Update summary stats
function updateCleaningSummary(data) {
    if (!data || !data.file_info) return;
    
    const rows = document.getElementById('statRows');
    const cols = document.getElementById('statColumns');
    const missing = document.getElementById('statMissing');
    const dup = document.getElementById('statDuplicates');
    
    if (rows) rows.textContent = data.file_info.rows || 0;
    if (cols) cols.textContent = data.file_info.columns || 0;
    if (missing) {
        const totalMissing = Object.values(data.file_info.missing_values || {}).reduce((a, b) => a + b, 0);
        missing.textContent = totalMissing;
    }
    if (dup) dup.textContent = data.file_info.duplicate_rows || 0;
}

// API calls
async function apiCall(endpoint, method = 'POST', body = null) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            }
        };
        if (body) {
            options.body = JSON.stringify(body);
        }
        
        const response = await fetch(endpoint, options);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API Error:', error);
        return { success: false, error: error.message };
    }
}

// Cleaning functions
async function removeDuplicates() {
    const result = await apiCall('/api/remove_duplicates');
    if (result.success) {
        showCleaningMessage('success', `✅ Removed ${result.removed} duplicate rows!`);
        updateCleaningSummary(result);
    } else {
        showCleaningMessage('error', `❌ ${result.error || 'Failed to remove duplicates'}`);
    }
}

async function handleMissingValues() {
    const strategy = document.getElementById('missingStrategy')?.value || 'drop';
    const fillValue = document.getElementById('fillValue')?.value || '';
    
    const result = await apiCall('/api/handle_missing', {
        strategy: strategy,
        fill_value: fillValue
    });
    
    if (result.success) {
        showCleaningMessage('success', `✅ Fixed ${result.fixed} missing values!`);
        updateCleaningSummary(result);
    } else {
        showCleaningMessage('error', `❌ ${result.error || 'Failed to handle missing values'}`);
    }
}

async function removeOutliers() {
    const column = document.getElementById('outlierColumn')?.value;
    const method = document.getElementById('outlierMethod')?.value || 'iqr';
    const threshold = parseFloat(document.getElementById('outlierThreshold')?.value || 1.5);
    
    if (!column) {
        showCleaningMessage('error', '❌ Please select a column');
        return;
    }
    
    const result = await apiCall('/api/remove_outliers', {
        column: column,
        method: method,
        threshold: threshold
    });
    
    if (result.success) {
        showCleaningMessage('success', `✅ Removed ${result.removed} outliers from '${column}'!`);
        updateCleaningSummary(result);
    } else {
        showCleaningMessage('error', `❌ ${result.error || 'Failed to remove outliers'}`);
    }
}

async function cleanColumnNames() {
    const result = await apiCall('/api/clean_columns');
    if (result.success) {
        showCleaningMessage('success', `✅ Cleaned ${result.changed} column names!`);
        updateCleaningSummary(result);
    } else {
        showCleaningMessage('error', `❌ ${result.error || 'Failed to clean column names'}`);
    }
}

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    // Missing value strategy toggle
    const strategySelect = document.getElementById('missingStrategy');
    const fillGroup = document.getElementById('fillValueGroup');
    
    if (strategySelect && fillGroup) {
        strategySelect.addEventListener('change', function() {
            if (this.value === 'fill') {
                fillGroup.style.display = 'block';
            } else {
                fillGroup.style.display = 'none';
            }
        });
    }
    
    // Populate outlier column dropdown with numeric columns
    // This will be populated from the backend
});

// Export functions for use in HTML
window.removeDuplicates = removeDuplicates;
window.handleMissing = handleMissingValues;
window.removeOutliers = removeOutliers;
window.cleanColumns = cleanColumnNames;