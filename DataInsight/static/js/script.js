// ========================================
// Navigation Toggle (Mobile)
// ========================================
document.addEventListener('DOMContentLoaded', function() {
    const navToggle = document.getElementById('navToggle');
    const navMenu = document.getElementById('navMenu');
    
    if (navToggle && navMenu) {
        navToggle.addEventListener('click', function() {
            navMenu.classList.toggle('active');
            const icon = this.querySelector('i');
            if (navMenu.classList.contains('active')) {
                icon.className = 'fas fa-times';
            } else {
                icon.className = 'fas fa-bars';
            }
        });
    }
    
    // ========================================
    // Flash Messages Auto Dismiss
    // ========================================
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(function(msg) {
        // Auto dismiss after 5 seconds
        setTimeout(function() {
            msg.style.opacity = '0';
            msg.style.transform = 'translateX(20px)';
            setTimeout(function() {
                msg.style.display = 'none';
            }, 300);
        }, 5000);
        
        // Close button
        const closeBtn = msg.querySelector('.flash-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', function() {
                msg.style.opacity = '0';
                msg.style.transform = 'translateX(20px)';
                setTimeout(function() {
                    msg.style.display = 'none';
                }, 300);
            });
        }
    });
    
    // ========================================
    // Active Navigation Link
    // ========================================
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-menu li a');
    navLinks.forEach(function(link) {
        const href = link.getAttribute('href');
        if (href === currentPath || (currentPath !== '/' && href !== '/' && currentPath.startsWith(href))) {
            link.classList.add('active');
        } else if (currentPath === '/' && href === '/') {
            link.classList.add('active');
        }
    });
});

// ========================================
// Utility Functions
// ========================================

/**
 * Format file size in bytes to human readable format
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

/**
 * Get file extension from filename
 */
function getFileExtension(filename) {
    return filename.split('.').pop().toLowerCase();
}

/**
 * Check if file is valid (CSV or Excel)
 */
function isValidFile(filename) {
    const validExtensions = ['csv', 'xlsx', 'xls'];
    const ext = getFileExtension(filename);
    return validExtensions.includes(ext);
}

/**
 * Get file icon based on type
 */
function getFileIcon(filename) {
    const ext = getFileExtension(filename);
    switch(ext) {
        case 'csv':
            return 'fa-file-csv';
        case 'xlsx':
        case 'xls':
            return 'fa-file-excel';
        default:
            return 'fa-file';
    }
}

// ========================================
// Loading State
// ========================================
function showLoading(buttonId, text) {
    const btn = document.getElementById(buttonId);
    if (btn) {
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> ' + (text || 'Loading...');
        btn.disabled = true;
        btn.dataset.originalText = originalText;
    }
}

function hideLoading(buttonId) {
    const btn = document.getElementById(buttonId);
    if (btn && btn.dataset.originalText) {
        btn.innerHTML = btn.dataset.originalText;
        btn.disabled = false;
        delete btn.dataset.originalText;
    }
}

// ========================================
// Export functions for use in other files
// ========================================
window.formatFileSize = formatFileSize;
window.getFileExtension = getFileExtension;
window.isValidFile = isValidFile;
window.getFileIcon = getFileIcon;
window.showLoading = showLoading;
window.hideLoading = hideLoading;

console.log('DataInsight v1.0.0 loaded successfully! 🚀');