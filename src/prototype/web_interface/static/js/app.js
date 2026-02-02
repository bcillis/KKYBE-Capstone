// Main application JavaScript

let testStatusInterval = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('testForm');
    form.addEventListener('submit', handleFormSubmit);
    
    // Check for running tests
    checkTestStatus();
});

// Handle form submission
async function handleFormSubmit(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const params = {
        bootstrap_servers: formData.get('bootstrap_servers').split(',').map(s => s.trim()),
        topic: formData.get('topic'),
        duration: parseInt(formData.get('duration')),
        producer_count: parseInt(formData.get('producer_count')),
        consumer_count: parseInt(formData.get('consumer_count')),
        message_size: parseInt(formData.get('message_size')),
        messages_per_second: parseInt(formData.get('messages_per_second')),
        workload_type: formData.get('workload_type')
    };
    
    try {
        const response = await fetch('/api/run-test', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(params)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showTestBanner();
            startStatusPolling();
            showNotification('Test started successfully', 'success');
        } else {
            showNotification(result.error || 'Failed to start test', 'error');
        }
    } catch (error) {
        showNotification('Error starting test: ' + error.message, 'error');
    }
}

// Check test status
async function checkTestStatus() {
    try {
        const response = await fetch('/api/status');
        const status = await response.json();
        
        if (status.running) {
            showTestBanner();
            startStatusPolling();
        }
    } catch (error) {
        console.error('Error checking status:', error);
    }
}

// Start polling test status
function startStatusPolling() {
    if (testStatusInterval) return;
    
    testStatusInterval = setInterval(async () => {
        try {
            const response = await fetch('/api/status');
            const status = await response.json();
            
            if (!status.running) {
                hideTestBanner();
                stopStatusPolling();
                showNotification('Test completed', 'success');
            }
        } catch (error) {
            console.error('Error polling status:', error);
        }
    }, 2000);
}

// Stop polling
function stopStatusPolling() {
    if (testStatusInterval) {
        clearInterval(testStatusInterval);
        testStatusInterval = null;
    }
}

// Show test banner
function showTestBanner() {
    const banner = document.getElementById('testStatusBanner');
    banner.style.display = 'flex';
}

// Hide test banner
function hideTestBanner() {
    const banner = document.getElementById('testStatusBanner');
    banner.style.display = 'none';
}

// Stop test
async function stopTest() {
    try {
        const response = await fetch('/api/stop-test', {
            method: 'POST'
        });
        
        if (response.ok) {
            showNotification('Test stopping...', 'info');
        }
    } catch (error) {
        showNotification('Error stopping test: ' + error.message, 'error');
    }
}

// Reset form
function resetForm() {
    document.getElementById('testForm').reset();
}

// Load preset
function loadPreset() {
    // Example preset
    document.getElementById('duration').value = 300;
    document.getElementById('producer_count').value = 5;
    document.getElementById('consumer_count').value = 3;
    document.getElementById('message_size').value = 2048;
    document.getElementById('messages_per_second').value = 1000;
    document.getElementById('workload_type').value = 'mixed';
    
    showNotification('Preset loaded', 'info');
}

// Show notification (simple implementation)
function showNotification(message, type) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        background: ${type === 'success' ? 'var(--accent-success)' : 
                     type === 'error' ? 'var(--accent-danger)' : 
                     'var(--accent-primary)'};
        color: white;
        border-radius: 6px;
        z-index: 2000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}

// Add animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
