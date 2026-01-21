// Test history JavaScript

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadTests();
});

// Load test list
async function loadTests() {
    const testList = document.getElementById('testList');
    
    try {
        const response = await fetch('/api/tests');
        const tests = await response.json();
        
        if (tests.length === 0) {
            testList.innerHTML = `
                <div class="loading">
                    <span>No tests found. Run a test to see results here.</span>
                </div>
            `;
            return;
        }
        
        testList.innerHTML = tests.map(test => renderTestItem(test)).join('');
    } catch (error) {
        testList.innerHTML = `
            <div class="loading">
                <span style="color: var(--accent-danger);">Error loading tests: ${error.message}</span>
            </div>
        `;
    }
}

// Render test item
function renderTestItem(test) {
    const timestamp = new Date(test.timestamp).toLocaleString();
    const status = test.status || 'completed';
    const statusClass = status === 'completed' ? 'completed' : 
                        status === 'failed' ? 'failed' : 'running';
    
    // Extract key metrics
    const produceLatency = test.metrics?.latency?.produce?.p95 || 0;
    const consumeLatency = test.metrics?.latency?.consume?.p95 || 0;
    const produceOps = test.metrics?.throughput?.produce?.avg_ops_per_second || 0;
    const totalCost = test.cost?.total_cost || 0;
    
    return `
        <div class="test-item" onclick="showTestDetail('${test.id}')">
            <div class="test-header">
                <div class="test-title">${test.test_name || test.id}</div>
                <div class="test-status ${statusClass}">
                    ${status.toUpperCase()}
                </div>
            </div>
            <div class="test-meta">
                <span>⏱ ${timestamp}</span>
                <span>📊 ${test.config?.duration || 0}s duration</span>
                <span>🔄 ${test.config?.producer_count || 0}P / ${test.config?.consumer_count || 0}C</span>
            </div>
            <div class="test-metrics">
                <div class="metric">
                    <div class="metric-label">Produce P95</div>
                    <div class="metric-value">${produceLatency.toFixed(2)} ms</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Consume P95</div>
                    <div class="metric-value">${consumeLatency.toFixed(2)} ms</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Throughput</div>
                    <div class="metric-value">${produceOps.toFixed(0)} ops/s</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Est. Cost</div>
                    <div class="metric-value">$${totalCost.toFixed(4)}</div>
                </div>
            </div>
        </div>
    `;
}

// Show test detail
async function showTestDetail(testId) {
    const modal = document.getElementById('testModal');
    const modalTitle = document.getElementById('modalTitle');
    const modalBody = document.getElementById('modalBody');
    
    try {
        const response = await fetch(`/api/test/${testId}`);
        const test = await response.json();
        
        modalTitle.textContent = test.test_name || testId;
        modalBody.innerHTML = renderTestDetail(test);
        
        modal.style.display = 'flex';
    } catch (error) {
        alert('Error loading test details: ' + error.message);
    }
}

// Render test detail
function renderTestDetail(test) {
    const metrics = test.metrics || {};
    const latency = metrics.latency || {};
    const throughput = metrics.throughput || {};
    const remoteStorage = metrics.remote_storage || {};
    const cost = test.cost || {};
    
    return `
        <div class="metric-grid">
            <div class="metric-card">
                <h3>Produce Latency</h3>
                <div class="value">${(latency.produce?.p95 || 0).toFixed(2)}<span class="unit">ms</span></div>
                <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                    P50: ${(latency.produce?.p50 || 0).toFixed(2)}ms | 
                    P99: ${(latency.produce?.p99 || 0).toFixed(2)}ms
                </div>
            </div>
            
            <div class="metric-card">
                <h3>Consume Latency</h3>
                <div class="value">${(latency.consume?.p95 || 0).toFixed(2)}<span class="unit">ms</span></div>
                <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                    P50: ${(latency.consume?.p50 || 0).toFixed(2)}ms | 
                    P99: ${(latency.consume?.p99 || 0).toFixed(2)}ms
                </div>
            </div>
            
            <div class="metric-card">
                <h3>Throughput</h3>
                <div class="value">${(throughput.produce?.avg_ops_per_second || 0).toFixed(0)}<span class="unit">ops/s</span></div>
                <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                    ${(throughput.produce?.avg_mb_per_second || 0).toFixed(2)} MB/s
                </div>
            </div>
            
            <div class="metric-card">
                <h3>Storage Cost</h3>
                <div class="value">$${(cost.storage_cost || 0).toFixed(4)}</div>
                <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                    Storage only
                </div>
            </div>
            
            <div class="metric-card">
                <h3>Request Cost</h3>
                <div class="value">$${((cost.put_request_cost || 0) + (cost.get_request_cost || 0)).toFixed(4)}</div>
                <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                    PUT + GET requests
                </div>
            </div>
            
            <div class="metric-card">
                <h3>Total Cost</h3>
                <div class="value">$${(cost.total_cost || 0).toFixed(4)}</div>
                <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                    Test period
                </div>
            </div>
        </div>
        
        <div style="margin-top: 24px;">
            <h3 style="margin-bottom: 16px; font-size: 14px; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.5px;">Remote Storage</h3>
            <div class="metric-grid">
                <div class="metric-card">
                    <h3>Segment Copies</h3>
                    <div class="value">${remoteStorage.segment_copies || 0}</div>
                </div>
                
                <div class="metric-card">
                    <h3>Segment Fetches</h3>
                    <div class="value">${remoteStorage.segment_fetches || 0}</div>
                </div>
                
                <div class="metric-card">
                    <h3>Cache Hit Rate</h3>
                    <div class="value">${(remoteStorage.cache_hit_rate_percent || 0).toFixed(1)}<span class="unit">%</span></div>
                </div>
            </div>
        </div>
        
        <div style="margin-top: 24px;">
            <h3 style="margin-bottom: 16px; font-size: 14px; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.5px;">Configuration</h3>
            <div style="background: var(--bg-primary); border: 1px solid var(--border-color); border-radius: 8px; padding: 16px;">
                <pre style="margin: 0; font-size: 13px; color: var(--text-secondary); overflow-x: auto;">${JSON.stringify(test.config, null, 2)}</pre>
            </div>
        </div>
        
        ${cost.monthly_projection ? `
        <div style="margin-top: 24px; padding: 16px; background: rgba(94, 106, 210, 0.1); border: 1px solid rgba(94, 106, 210, 0.2); border-radius: 8px;">
            <h3 style="margin-bottom: 8px; font-size: 14px; color: var(--accent-primary);">Monthly Cost Projection</h3>
            <div style="font-size: 24px; font-weight: 600; color: var(--text-primary);">
                $${(cost.monthly_projection.total_cost || 0).toFixed(2)}<span style="font-size: 14px; color: var(--text-secondary); margin-left: 4px;">/month</span>
            </div>
            <div style="margin-top: 8px; font-size: 13px; color: var(--text-secondary);">
                Based on current usage patterns
            </div>
        </div>
        ` : ''}
    `;
}

// Close modal
function closeModal() {
    document.getElementById('testModal').style.display = 'none';
}

// Refresh tests
function refreshTests() {
    loadTests();
}

// Close modal on outside click
window.addEventListener('click', function(event) {
    const modal = document.getElementById('testModal');
    if (event.target === modal) {
        closeModal();
    }
});
