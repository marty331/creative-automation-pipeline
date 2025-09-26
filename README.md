# Creative Automation Pipeline

An AI-powered creative automation system for generating scalable social media campaigns using OpenAI's DALL-E 3 and GPT-4, with AWS S3 storage and comprehensive compliance checking.

## Features

- **AI-Powered Generation**: Uses DALL-E 3 for image generation and GPT-4 for copy localization
- **Multi-Format Support**: Generates assets in multiple aspect ratios (1:1, 9:16, 16:9, 4:5)
- **Brand Compliance**: Automated brand guideline and legal compliance checking
- **Quality Assurance**: Image quality analysis and enhancement
- **Scalable Storage**: AWS S3 integration with organized asset management
- **AI Agent Monitoring**: Intelligent campaign monitoring and stakeholder notifications
- **Real-time Analytics**: Performance tracking and compliance reporting

## 🏗️ Architecture

```
Frontend (React) → FastAPI Backend → OpenAI APIs (DALL-E 3 + GPT-4)
                                  ↓
                              AWS S3 Storage
                                  ↓
                          AI Agent Monitoring System
```

## 📋 Prerequisites

- Python 3.12+
- Docker & Docker Compose
- OpenAI API key with DALL-E 3 and GPT-4 access
- AWS account with S3 access

## 🔧 Installation & Setup

### 1. Clone Repository
```bash
git clone https://github.com/marty331/creative-automation-pipeline.git
cd creative-automation-pipeline
```

### 2. Environment Configuration
```bash
# Copy environment template
cp backend/.env.example backend/.env

# Edit backend/.env with your credentials:
OPENAI_API_KEY=your_openai_api_key_here
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
S3_BUCKET_INPUT=your-input-bucket-name
S3_BUCKET_OUTPUT=your-output-bucket-name
```

### 3. Start Services
```bash
# Start all services with Docker Compose
docker compose up --build

# View logs
docker compose logs -f backend

# Check service status
docker compose ps

# Stop application
docker compose down
```

### 4. Verify Installation
```bash
# Check API health
curl http://localhost:8000/api/v1/health

# Access API documentation
open http://localhost:8000/api/docs

# Frontend
open http://localhost:3000
```

## 🎯 Usage Examples

### Basic Campaign Creation

#### 1. Prepare Campaign Brief (JSON)
```json
{
  "brief": {
    "products": [
      {
        "name": "EcoBottle Pro",
        "category": "sustainable drinkware",
        "description": "Premium insulated water bottle made from recycled materials",
        "price": 29.99,
        "currency": "USD"
      },
      {
        "name": "EcoBottle Mini",
        "category": "sustainable drinkware", 
        "description": "Compact eco-friendly bottle for on-the-go hydration",
        "price": 19.99,
        "currency": "USD"
      }
    ],
    "target_region": "North America",
    "target_audience": {
      "age_range": "25-40",
      "gender": "all",
      "interests": ["sustainability", "fitness", "outdoor activities"],
      "location": "Urban areas"
    },
    "campaign_message": "Stay hydrated sustainably with our eco-friendly bottle collection",
    "aspect_ratios": ["square", "story", "landscape"],
    "language": "en"
  },
  "generate_missing": true,
  "force_regenerate": false
}
```

#### 2. Submit Campaign
```bash
curl -X POST http://localhost:8000/api/v1/campaigns \
  -H "Content-Type: application/json" \
  -d @campaign_brief.json
```

#### 3. Check Status
```bash
# Get campaign status
curl http://localhost:8000/api/v1/campaigns/{campaign_id}

# List all campaigns
curl http://localhost:8000/api/v1/campaigns
```

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | System health check |
| `POST` | `/api/v1/campaigns` | Create new campaign |
| `GET` | `/api/v1/campaigns/{id}` | Get campaign status |
| `GET` | `/api/v1/campaigns` | List campaigns |
| `DELETE` | `/api/v1/campaigns/{id}` | Delete campaign |
| `GET` | `/api/v1/health/monitoring` | Monitoring dashboard |

## 🔍 Key Design Decisions

### 1. **FastAPI Framework**
- **Why**: High performance, automatic API documentation, excellent async support
- **Benefits**: Built-in validation, OpenAPI integration, type safety

### 2. **Microservices Architecture**
- **Services**: GenAI, Storage, Image Processing, Compliance, Agent Monitoring
- **Benefits**: Modular design, easy testing, scalable components

### 3. **AWS S3 Storage**
- **Structure**: Organized by campaign/product/aspect-ratio
- **Benefits**: Scalable, reliable, cost-effective for asset storage

### 4. **AI Agent System**
- **Purpose**: Proactive monitoring and stakeholder communication
- **Features**: Quality assessment, timeout detection, automated alerts

### 5. **Comprehensive Compliance**
- **Brand Compliance**: Logo detection, color validation, style consistency
- **Legal Compliance**: Prohibited word filtering, claim validation
- **Quality Assurance**: Image quality metrics, enhancement suggestions

## 📊 Generated Asset Structure

```
output/
├── {campaign_id}/
│   ├── {product_name}/
│   │   ├── square/
│   │   │   └── product_square_20240101_120000.jpg
│   │   ├── story/
│   │   │   └── product_story_20240101_120000.jpg
│   │   └── landscape/
│   │       └── product_landscape_20240101_120000.jpg
│   └── compliance_reports/
│       └── campaign_compliance_summary.json
```

## 🛠️ Development

### Running Tests (Coming soon)
```bash
# Unit tests
cd backend
python -m pytest tests/ -v

# Test specific service
python -m pytest tests/test_campaigns.py -v

# Coverage report
python -m pytest --cov=app tests/
```

### Code Quality (must have virtual environment activated)
```bash
# Format code
python3 -m black app/

# Lint code
flake8 app/
```

### Adding New Features

1. **New Service**: Add to `app/services/`
2. **New Models**: Update `app/models/`
3. **New Routes**: Add to `app/api/routes/`
4. **Configuration**: Update `app/config.py`

## ⚡ Performance Optimizations

- **Async Operations**: All I/O operations use async/await
- **Image Processing**: Optimized PIL operations with quality controls
- **Caching**: Strategic caching of generated assets
- **Rate Limiting**: Built-in API rate limiting
- **Resource Management**: Proper cleanup of image resources

## 🔐 Security Features

- **Input Validation**: Comprehensive Pydantic model validation
- **Rate Limiting**: Configurable request rate limits
- **Error Handling**: Structured error responses without sensitive data
- **Secure Storage**: AWS S3 with proper IAM permissions
- **Content Filtering**: Legal compliance and prohibited content detection

## 📈 Monitoring & Analytics

### Health Checks
```bash
# Basic health
curl http://localhost:8000/api/v1/health

# Detailed diagnostics
curl http://localhost:8000/api/v1/health/detailed

# Monitoring dashboard
curl http://localhost:8000/api/v1/health/monitoring
```

### Key Metrics
- **Campaign Velocity**: Processing time per campaign
- **Quality Score**: Average compliance scores
- **Success Rate**: Percentage of successful generations
- **Resource Usage**: Storage and API consumption

## 🚨 Troubleshooting

### Common Issues

#### 1. OpenAI API Errors
```bash
# Check API key
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://api.openai.com/v1/models

# Solution: Verify API key and billing status
```

#### 2. AWS S3 Connection Issues
```bash
# Test AWS credentials
aws s3 ls

# Solution: Check AWS credentials and bucket permissions
```

#### 3. Image Processing Failures
```bash
# Check logs
docker-compose logs backend | grep "image_processing"

# Solution: Verify image format and size limits
```

#### 4. Memory Issues
```bash
# Monitor resource usage
docker stats creative-pipeline-backend

# Solution: Increase Docker memory limit or optimize image processing
```

### Debug Mode
```bash
# Enable debug logging
echo "DEBUG=true" >> backend/.env
docker-compose restart backend

# View detailed logs
docker-compose logs -f backend
```

## 🎛️ Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DEBUG` | `false` | Enable debug logging |
| `RATE_LIMIT_REQUESTS` | `100` | Requests per hour |
| `MAX_IMAGE_SIZE` | `10485760` | Max image size (bytes) |
| `OUTPUT_QUALITY` | `90` | JPEG quality (1-100) |
| `DALLE_SIZE` | `1024x1024` | Generated image size |


## 📝 Assumptions & Limitations

### Current Assumptions
1. **English Primary**: Default language is English (multi-language supported)
2. **Standard Formats**: Supports JPEG, PNG, WEBP formats
3. **OpenAI Access**: Requires GPT-4 and DALL-E 3 API access
4. **AWS S3**: Uses AWS S3 for storage (configurable)

### Known Limitations
1. **Batch Processing**: Current version processes campaigns sequentially
2. **Logo Detection**: Simplified logo detection (could use advanced CV)
3. **Real-time Scaling**: Not optimized for thousands of concurrent campaigns
4. **Advanced Analytics**: Basic analytics implementation

### Future Enhancements
- [ ] Full testing suite for backend and frontend
- [ ] Batch campaign processing
- [ ] Advanced computer vision for logo/brand detection
- [ ] Multi-cloud storage support
- [ ] Advanced analytics dashboard
- [ ] Campaign templates and presets
- [ ] A/B testing framework
- [ ] Integration with social media APIs

## 📄 License

This project is for interview/demonstration purposes.

---

**Built with**: FastAPI, OpenAI APIs, AWS S3, Docker, Python 3.12