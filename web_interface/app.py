"""
Web interface for Kafka Remote Storage Testing Framework.

A professional, minimal web UI for running tests and viewing results.
"""

import os
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import mimetypes

from kafka_remote_tester.core.test_runner import TestRunner
from kafka_remote_tester.core.config import WorkloadConfig


class TestDatabase:
    """Simple JSON-based database for test results."""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            # Use absolute path based on script location
            script_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(script_dir, "test_history.json")
        self.db_path = db_path
        self.ensure_db_exists()
    
    def ensure_db_exists(self):
        """Create database file if it doesn't exist."""
        if not os.path.exists(self.db_path):
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            with open(self.db_path, 'w') as f:
                json.dump([], f)
    
    def add_test(self, test_data: Dict[str, Any]):
        """Add a test run to history."""
        tests = self.get_all_tests()
        tests.insert(0, test_data)  # Add to beginning
        
        with open(self.db_path, 'w') as f:
            json.dump(tests, f, indent=2)
    
    def get_all_tests(self) -> List[Dict[str, Any]]:
        """Get all test runs."""
        try:
            with open(self.db_path, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def get_test(self, test_id: str) -> Dict[str, Any]:
        """Get a specific test by ID."""
        tests = self.get_all_tests()
        for test in tests:
            if test.get('id') == test_id:
                return test
        return None


# Global state
current_test = None
test_db = TestDatabase()


class WebInterfaceHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the web interface."""
    
    def log_message(self, format, *args):
        """Suppress default request logging."""
        pass
    
    def do_GET(self):
        """Handle GET requests."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/' or path == '/index.html':
            self.serve_file('web_interface/templates/index.html', 'text/html')
        elif path == '/history':
            self.serve_file('web_interface/templates/history.html', 'text/html')
        elif path == '/docs':
            self.serve_file('web_interface/templates/docs.html', 'text/html')
        elif path.startswith('/static/'):
            self.serve_static_file(path)
        elif path == '/api/tests':
            self.serve_test_list()
        elif path.startswith('/api/test/'):
            test_id = path.split('/')[-1]
            self.serve_test_detail(test_id)
        elif path == '/api/status':
            self.serve_test_status()
        elif path == '/api/docs':
            self.serve_docs_list()
        elif path.startswith('/api/doc/'):
            doc_name = path.split('/')[-1]
            self.serve_doc_content(doc_name)
        else:
            self.send_error(404)
    
    def do_POST(self):
        """Handle POST requests."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/api/run-test':
            self.handle_run_test()
        elif path == '/api/stop-test':
            self.handle_stop_test()
        else:
            self.send_error(404)
    
    def serve_file(self, filepath: str, content_type: str):
        """Serve a file."""
        try:
            # Convert relative path to absolute based on script location
            if not os.path.isabs(filepath):
                script_dir = os.path.dirname(os.path.abspath(__file__))
                filepath = os.path.join(script_dir, '..', filepath)
            
            # Security check - ensure file is in allowed directory
            filepath = os.path.realpath(filepath)
            allowed_base = Path(__file__).parent.parent.resolve()
            if not filepath.startswith(str(allowed_base)):
                self.send_error(403)
                return
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except FileNotFoundError:
            self.send_error(404)
    
    def serve_static_file(self, path: str):
        """Serve static files (CSS, JS, images)."""
        filepath = path.lstrip('/')
        
        try:
            # Determine content type
            content_type, _ = mimetypes.guess_type(filepath)
            if not content_type:
                content_type = 'application/octet-stream'
            
            with open(filepath, 'rb') as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_error(404)
    
    def serve_test_list(self):
        """Serve list of all tests."""
        tests = test_db.get_all_tests()
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(tests).encode('utf-8'))
    
    def serve_test_detail(self, test_id: str):
        """Serve details of a specific test."""
        test = test_db.get_test(test_id)
        
        if test:
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(test).encode('utf-8'))
        else:
            self.send_error(404)
    
    def serve_test_status(self):
        """Serve current test status."""
        global current_test
        
        status = {
            'running': current_test is not None,
            'current_test': current_test
        }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(status).encode('utf-8'))
    
    def handle_run_test(self):
        """Handle test run request."""
        global current_test
        
        if current_test:
            self.send_response(400)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                'error': 'A test is already running'
            }).encode('utf-8'))
            return
        
        # Read request body
        content_length = int(self.headers['Content-Length'])
        body = self.rfile.read(content_length)
        params = json.loads(body.decode('utf-8'))
        
        # Start test in background thread
        test_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        current_test = {
            'id': test_id,
            'status': 'running',
            'started_at': datetime.now().isoformat()
        }
        
        thread = threading.Thread(
            target=run_test_background,
            args=(test_id, params)
        )
        thread.daemon = True
        thread.start()
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'test_id': test_id,
            'status': 'started'
        }).encode('utf-8'))
    
    def handle_stop_test(self):
        """Handle test stop request."""
        global current_test
        
        if current_test:
            current_test['status'] = 'stopping'
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'status': 'stopping'
        }).encode('utf-8'))
    
    def serve_docs_list(self):
        """Serve list of available documentation files."""
        docs_dir = Path(__file__).parent.parent / 'docs'
        docs = []
        
        # Add main docs
        doc_files = [
            ('QUICK_START.md', 'Quick Start Guide'),
            ('USER_GUIDE.md', 'User Guide'),
            ('API_REFERENCE.md', 'API Reference'),
            ('PLUGIN_DEVELOPMENT.md', 'Plugin Development'),
        ]
        
        # Also add root-level docs
        root_docs = [
            ('../GET_STARTED.md', 'Get Started'),
            ('../LOCAL_TESTING.md', 'Local Testing'),
            ('../README_APP.md', 'README'),
        ]
        
        for file_path, title in doc_files:
            full_path = docs_dir / file_path
            if full_path.exists():
                docs.append({
                    'name': file_path,
                    'title': title,
                    'path': file_path
                })
        
        for file_path, title in root_docs:
            full_path = docs_dir / file_path
            if full_path.exists():
                docs.append({
                    'name': file_path.replace('../', ''),
                    'title': title,
                    'path': file_path
                })
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(docs).encode('utf-8'))
    
    def serve_doc_content(self, doc_name: str):
        """Serve content of a documentation file."""
        docs_dir = Path(__file__).parent.parent / 'docs'
        
        # Handle different doc locations
        if doc_name in ['GET_STARTED.md', 'LOCAL_TESTING.md', 'README_APP.md']:
            doc_path = docs_dir / '..' / doc_name
        else:
            doc_path = docs_dir / doc_name
        
        doc_path = doc_path.resolve()
        
        # Security check - ensure file is in allowed directories
        allowed_base = Path(__file__).parent.parent.resolve()
        if not str(doc_path).startswith(str(allowed_base)):
            self.send_error(403)
            return
        
        if doc_path.exists() and doc_path.suffix == '.md':
            with open(doc_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.send_response(200)
            self.send_header('Content-type', 'text/plain; charset=utf-8')
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        else:
            self.send_error(404)


def run_test_background(test_id: str, params: Dict[str, Any]):
    """Run a test in the background."""
    global current_test
    
    try:
        # Create configuration
        config = WorkloadConfig(
            bootstrap_servers=params.get('bootstrap_servers', ['localhost:9092']),
            topic=params.get('topic', 'test-topic'),
            duration=params.get('duration', 300),
            producer_count=params.get('producer_count', 2),
            consumer_count=params.get('consumer_count', 2),
            message_size=params.get('message_size', 1024),
            messages_per_second=params.get('messages_per_second', 100),
            workload_type=params.get('workload_type', 'sequential')
        )
        
        # Run test
        runner = TestRunner(
            config=config,
            test_name=f"web_test_{test_id}",
            output_dir='results/web_tests'
        )
        
        results = runner.run()
        
        # Save to database
        test_data = results.to_dict()
        test_data['id'] = test_id
        test_data['status'] = 'completed'
        test_data['completed_at'] = datetime.now().isoformat()
        
        test_db.add_test(test_data)
        
        current_test = None
        
    except Exception as e:
        # Log error
        error_data = {
            'id': test_id,
            'status': 'failed',
            'error': str(e),
            'completed_at': datetime.now().isoformat()
        }
        test_db.add_test(error_data)
        current_test = None


def start_server(port: int = 8080):
    """Start the web server."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, WebInterfaceHandler)
    
    print(f"")
    print(f"╔══════════════════════════════════════════════════════════╗")
    print(f"║  Kafka Remote Storage Testing - Web Interface           ║")
    print(f"╠══════════════════════════════════════════════════════════╣")
    print(f"║  Server running at: http://localhost:{port:<25}║")
    print(f"║  Press Ctrl+C to stop                                    ║")
    print(f"╚══════════════════════════════════════════════════════════╝")
    print(f"")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.shutdown()


if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    start_server(port)
