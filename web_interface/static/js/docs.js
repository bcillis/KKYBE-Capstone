// Documentation viewer JavaScript

// Simple markdown to HTML converter
function markdownToHtml(markdown) {
    let html = markdown;
    
    // Headers
    html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
    
    // Bold
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    // Italic
    html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
    
    // Code blocks
    html = html.replace(/```([^`]+)```/gs, '<pre><code>$1</code></pre>');
    
    // Inline code
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Links
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
    
    // Blockquotes
    html = html.replace(/^> (.*$)/gim, '<blockquote>$1</blockquote>');
    
    // Unordered lists - mark list items
    html = html.replace(/^\* (.*$)/gim, '<li>$1</li>');
    html = html.replace(/^- (.*$)/gim, '<li>$1</li>');
    
    // Wrap consecutive list items in ul tags
    html = html.replace(/(<li>.*?<\/li>\n?)+/g, function(match) {
        return '<ul>' + match + '</ul>';
    });
    
    // Line breaks to paragraphs
    html = html.split('\n\n').map(p => {
        if (!p.match(/^<(h[1-6]|ul|ol|pre|blockquote)/)) {
            return '<p>' + p + '</p>';
        }
        return p;
    }).join('\n');
    
    return html;
}

// Load documentation list
async function loadDocsList() {
    const docsList = document.getElementById('docsList');
    
    try {
        const response = await fetch('/api/docs');
        const docs = await response.json();
        
        if (docs.length === 0) {
            docsList.innerHTML = '<p style="color: var(--text-tertiary); padding: 12px;">No documentation found</p>';
            return;
        }
        
        docsList.innerHTML = docs.map(doc => `
            <a class="doc-link" data-doc="${doc.name}" onclick="loadDoc('${doc.name}', '${doc.title}')">
                ${doc.title}
            </a>
        `).join('');
        
        // Load first doc by default
        if (docs.length > 0) {
            loadDoc(docs[0].name, docs[0].title);
        }
        
    } catch (error) {
        docsList.innerHTML = '<p style="color: var(--accent-danger); padding: 12px;">Error loading documentation</p>';
        console.error('Error loading docs:', error);
    }
}

// Load specific document
async function loadDoc(docName, docTitle) {
    const docsContent = document.getElementById('docsContent');
    
    // Update active link
    document.querySelectorAll('.doc-link').forEach(link => {
        link.classList.remove('active');
    });
    document.querySelector(`[data-doc="${docName}"]`)?.classList.add('active');
    
    // Show loading
    docsContent.innerHTML = `
        <div class="loading-docs">
            <div class="spinner"></div>
            <span style="margin-left: 12px;">Loading ${docTitle}...</span>
        </div>
    `;
    
    try {
        const response = await fetch(`/api/doc/${docName}`);
        
        if (!response.ok) {
            throw new Error('Failed to load document');
        }
        
        const markdown = await response.text();
        const html = markdownToHtml(markdown);
        
        docsContent.innerHTML = html;
        
        // Scroll to top
        docsContent.scrollTop = 0;
        
    } catch (error) {
        docsContent.innerHTML = `
            <div style="padding: 48px; text-align: center;">
                <p style="color: var(--accent-danger); font-size: 18px; margin-bottom: 12px;">Error loading document</p>
                <p style="color: var(--text-secondary);">${error.message}</p>
            </div>
        `;
        console.error('Error loading doc:', error);
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    loadDocsList();
});
