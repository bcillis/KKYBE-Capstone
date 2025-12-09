# Web Interface for Kafka Remote Storage Testing

A professional, minimal web interface for running Kafka remote storage tests and viewing results. Features a clean, dark UI inspired by Linear.

## Features

- **Test Configuration**: Easy-to-use form for configuring test parameters
- **Real-time Status**: Live updates on running tests
- **Test History**: View all past test runs with detailed metrics
- **Cost Analysis**: See estimated cloud costs for each test
- **Professional UI**: Clean, dark interface with smooth animations

## Starting the Web Interface

### Quick Start

```bash
# From the project root
cd web_interface
python app.py
```

The interface will be available at: `http://localhost:8080`

### Custom Port

```bash
python app.py 8000  # Run on port 8000
```

## Using the Interface

### Running a Test

1. Navigate to the home page (`/`)
2. Configure your test parameters:
   - **Kafka Configuration**: Bootstrap servers and topic name
   - **Workload Configuration**: Duration, producers, consumers, message size, etc.
3. Click "Start Test"
4. Monitor progress in the status banner
5. View results in Test History when complete

### Viewing Test History

1. Click "Test History" in the sidebar
2. Browse through past test runs
3. Click any test to view detailed metrics:
   - Latency statistics (P50, P95, P99)
   - Throughput measurements
   - Remote storage operations
   - Cost breakdown
   - Monthly cost projections

## Configuration Presets

The interface includes preset configurations for common scenarios:

- **Quick Test**: 60s, minimal resources
- **Standard Test**: 5min, moderate load
- **Stress Test**: 30min, high load

Click "Load Preset" to quickly apply a configuration.

## Test Parameters

### Kafka Configuration
- **Bootstrap Servers**: Comma-separated list of Kafka brokers
- **Topic Name**: Kafka topic for testing

### Workload Configuration
- **Duration**: Test duration in seconds
- **Workload Type**: Sequential, Random, Transactional, or Mixed
- **Producers**: Number of producer instances (1-20)
- **Consumers**: Number of consumer instances (1-20)
- **Message Size**: Size of each message in bytes
- **Messages/Second**: Target throughput across all producers

## API Endpoints

The web interface exposes these REST endpoints:

### GET Endpoints
- `GET /` - Main page (run tests)
- `GET /history` - Test history page
- `GET /api/tests` - List all test runs (JSON)
- `GET /api/test/<id>` - Get specific test details (JSON)
- `GET /api/status` - Get current test status (JSON)

### POST Endpoints
- `POST /api/run-test` - Start a new test
- `POST /api/stop-test` - Stop current test

## Architecture

### Frontend
- Pure HTML/CSS/JavaScript (no frameworks)
- Professional black UI with CSS custom properties
- Responsive design
- Real-time updates via polling

### Backend
- Python HTTP server (stdlib)
- JSON file-based test history
- Background thread for test execution
- Automatic result storage

## Test History Storage

Test results are stored in `web_interface/test_history.json` as a JSON array. Each test includes:
- Test ID and timestamp
- Configuration parameters
- Complete metrics (latency, throughput, remote storage)
- Cost breakdown and projections
- Test status (completed, failed, running)

## Customization

### Changing Colors

Edit `web_interface/static/css/style.css` and modify the CSS variables:

```css
:root {
    --accent-primary: #5E6AD2;  /* Main accent color */
    --accent-success: #30A46C;  /* Success color */
    --accent-danger: #E5484D;   /* Error color */
    /* ... */
}
```

### Adding New Test Presets

Modify `loadPreset()` in `web_interface/static/js/app.js`:

```javascript
function loadPreset() {
    // Your preset values
    document.getElementById('duration').value = 600;
    // ...
}
```

## Browser Compatibility

- Chrome/Edge: ✅ Full support
- Firefox: ✅ Full support
- Safari: ✅ Full support
- Mobile browsers: ✅ Responsive design

## Troubleshooting

### Port Already in Use
```bash
# Use a different port
python app.py 8081
```

### Kafka Connection Issues
- Ensure Kafka brokers are running and accessible
- Check bootstrap server addresses
- Verify network connectivity

### Test Not Starting
- Check that no other test is currently running
- Review browser console for JavaScript errors
- Verify Python backend is running without errors

## Development

### Project Structure
```
web_interface/
├── app.py                  # Python HTTP server
├── templates/
│   ├── index.html          # Main page
│   └── history.html        # History page
├── static/
│   ├── css/
│   │   └── style.css       # Professional black UI
│   └── js/
│       ├── app.js          # Main page logic
│       └── history.js      # History page logic
├── test_history.json       # Test results database
└── README.md              # This file
```

### Adding New Features

1. **Frontend**: Edit HTML templates and JavaScript files
2. **Backend**: Modify `app.py` to add new API endpoints
3. **Styling**: Update `style.css` for visual changes

## Security Considerations

⚠️ **Important**: This web interface is designed for development and testing environments.

For production use:
- Add authentication and authorization
- Use HTTPS
- Implement rate limiting
- Sanitize user inputs
- Use a production-ready web server (gunicorn, uvicorn)
- Implement CSRF protection

## Performance

- Supports multiple concurrent test views
- Efficient JSON storage for test history
- Automatic cleanup of old test data (can be configured)
- Minimal resource usage when idle

## Future Enhancements

Potential improvements:
- Real-time WebSocket updates for live metrics
- Test comparison view
- Export results to CSV/PDF
- Chart visualizations
- Test scheduling
- Email notifications
- Multi-user support with authentication
