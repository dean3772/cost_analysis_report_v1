# AWS Cost Analytics Lambda Function

This Python application runs as an AWS Lambda function to analyze organizational AWS costs and generate automated email reports with visualizations.

## Purpose

The Lambda function analyzes costs across your entire AWS Organization by:
- Retrieving all accounts and organizational units from AWS Organizations
- Collecting cost data from AWS Cost Explorer for specified time periods
- Filtering accounts based on configurable cost thresholds
- Generating professional charts showing cost trends
- Creating detailed CSV reports for further analysis
- Sending formatted HTML email reports via Amazon SES

## Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ AWS Organizations│    │  Cost Explorer   │    │      SES        │
│                 │    │                  │    │                 │
│ - List accounts │◄───┤ - Cost analysis  │◄───┤ - Email reports │
│ - Get OUs       │    │ - Usage data     │    │ - HTML + CSV    │
│ - Account info  │    │ - Time series    │    │ - Attachments   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## Core Components

### 1. Configuration Management
- **Environment Variables**: Runtime configuration from Terraform
- **AWS Clients**: Boto3 clients for Organizations, Cost Explorer, and SES
- **Logging**: Structured logging for monitoring and debugging
- **Error Handling**: Exception handling throughout

### 2. Data Collection
- **Account Discovery**: Paginated retrieval of all organization accounts
- **Cost Retrieval**: Monthly cost data for each account using Cost Explorer API
- **OU Analysis**: Organizational unit cost aggregation and trending
- **Threshold Filtering**: Focus on accounts exceeding cost thresholds

### 3. Data Processing
- **Pandas DataFrames**: Structured data manipulation for analysis
- **Time Series Analysis**: Multi-month cost trending and comparisons
- **Data Aggregation**: Account-level and OU-level cost summaries
- **CSV Generation**: Detailed reports for external analysis

### 4. Visualization
- **Matplotlib Charts**: Professional line graphs showing cost trends
- **Seaborn Styling**: Enhanced visual appearance for presentations
- **Multi-series Plots**: Account and OU trends on same visualizations
- **PNG Export**: High-quality images for email embedding

### 5. Report Generation
- **HTML Email**: Professional formatted reports with embedded charts
- **CSV Attachments**: Detailed data for spreadsheet analysis
- **SES Integration**: Reliable email delivery to multiple recipients
- **Error Reporting**: Failed delivery notifications and retry logic

## File Structure

```
src/lambda/
├── main.py              # Main Lambda function and orchestration
├── requirements.txt     # Python dependencies with versions
├── Dockerfile          # Container configuration for Lambda
└── README.md           # This documentation file
```

## Dependencies

### Core AWS Libraries
- **boto3**: AWS SDK for Python (Organizations, Cost Explorer, SES)
- **awslambdaric**: AWS Lambda Runtime Interface Client for containers

### Data Processing
- **pandas**: Data manipulation and analysis framework
- **python-dateutil**: Date/time handling and calculations

### Visualization
- **matplotlib**: Core plotting and chart generation library
- **seaborn**: Statistical visualization enhancements

## Environment Variables

The function requires these environment variables (configured via Terraform):

| Variable | Purpose | Example | Required |
|----------|---------|---------|----------|
| `COST_THRESHOLD` | Minimum monthly cost to include in reports | `500` | Yes |
| `SENDER_EMAIL` | Verified SES email for sending reports | `reports@company.com` | Yes |
| `RECIPIENT_EMAILS` | Comma-separated report recipients | `finance@company.com,cto@company.com` | Yes |
| `MONTHS_TO_ANALYZE` | Number of months to include in analysis | `3` | Yes |

## Function Flow

### Phase 1: Initialization
1. **Environment Setup**: Load and validate configuration variables
2. **AWS Clients**: Initialize boto3 clients with proper error handling
3. **Logging Configuration**: Set up structured logging for monitoring

### Phase 2: Data Collection
1. **Account Discovery**: Retrieve all accounts using Organizations API
2. **Cost Data Retrieval**: Get monthly costs for each account
3. **OU Information**: Collect organizational unit structure and relationships
4. **Threshold Filtering**: Focus on accounts exceeding cost thresholds

### Phase 3: Data Processing
1. **DataFrame Creation**: Structure data for analysis using pandas
2. **Time Series Preparation**: Organize costs by month and account/OU
3. **Aggregation**: Calculate totals, averages, and trends
4. **CSV Generation**: Create detailed reports for attachment

### Phase 4: Visualization
1. **Chart Generation**: Create professional cost trend visualizations
2. **Multi-series Plotting**: Show account and OU trends together
3. **Styling**: Apply professional formatting and colors
4. **Export**: Save charts as PNG images for email embedding

### Phase 5: Report Delivery
1. **HTML Generation**: Create formatted email with embedded charts
2. **Attachment Preparation**: Prepare CSV files for attachment
3. **SES Sending**: Deliver reports to configured recipients
4. **Confirmation**: Log successful delivery and any errors

## Key Functions

### `lambda_handler(event, context)`
- **Purpose**: Main entry point for Lambda execution
- **Orchestration**: Coordinates all phases of cost analysis
- **Error Handling**: Catches and logs any unhandled exceptions
- **Return**: Success/failure status for monitoring

### `get_accounts() -> List[Dict[str, Any]]`
- **Purpose**: Retrieve all accounts in the organization
- **Pagination**: Handles large organizations with multiple API pages
- **Error Handling**: Graceful failure with detailed error logging
- **Return**: List of account dictionaries with metadata

### `get_total_cost_accounts(ce, start, end, account_id) -> str`
- **Purpose**: Get cost data for specific account and time period
- **Filtering**: Excludes credits and refunds for accurate spending
- **API Integration**: Uses Cost Explorer get_cost_and_usage API
- **Return**: Cost amount as string, or "0" if no data/error

### `create_data_accounts(accounts) -> List[List[str]]`
- **Purpose**: Build dataset of account costs across time periods
- **Time Calculation**: Handles month boundaries and date arithmetic
- **Threshold Application**: Filters accounts below cost threshold
- **Return**: List of [month, account_id, account_name, cost] records

### `create_dataframe_accounts(data) -> pd.DataFrame`
- **Purpose**: Convert raw data into structured pandas DataFrame
- **Type Conversion**: Ensures proper data types for analysis
- **Indexing**: Sets up efficient data access patterns
- **Return**: Structured DataFrame ready for analysis and visualization

### Chart Generation Functions
- **Purpose**: Create professional visualizations of cost trends
- **Styling**: Apply consistent colors, fonts, and formatting
- **Multi-series**: Show multiple accounts/OUs on same chart
- **Export**: Save as high-quality PNG for email embedding

### Email Functions
- **Purpose**: Generate and send HTML reports with attachments
- **HTML Generation**: Create professional email formatting
- **Attachment Handling**: Embed charts and attach CSV files
- **SES Integration**: Reliable delivery with error handling

## Error Handling Strategy

### Graceful Degradation
- Individual account failures don't stop overall analysis
- Missing data returns default values (e.g., "0" for costs)
- Partial results are still reported if some data is available

### Logging
- All major operations are logged with timestamps
- Error messages include specific details for debugging
- Success metrics are logged for monitoring and optimization

### Exception Management
- Specific exception handling for AWS API errors
- Generic exception handling for unexpected errors
- All exceptions are logged before re-raising or returning defaults

## Performance Considerations

### Memory Usage
- Pandas DataFrames are memory-efficient for the expected data volumes
- Charts are generated in memory and immediately saved/transmitted
- Large datasets are processed in chunks when possible

### Execution Time
- API calls are the primary time constraint
- Parallel processing is used where possible
- Timeout handling prevents indefinite execution

### AWS API Limits
- Cost Explorer has rate limits that are respected
- Organizations API calls are minimized through efficient pagination
- SES sending limits are considered for large recipient lists

## Security Implementation

### IAM Permissions
- Function uses least-privilege IAM role
- Only necessary AWS services are accessible
- No administrative permissions granted

### Data Handling
- Cost data is processed in memory only
- No persistent storage of sensitive information
- Email transmission uses encrypted SES channels

### Input Validation
- Environment variables are validated on startup
- API responses are checked before processing
- Email addresses are validated before sending

## Monitoring and Debugging

### CloudWatch Integration
- All log messages go to CloudWatch Logs automatically
- Execution metrics are available in CloudWatch
- Custom metrics can be added for business monitoring

### Log Levels
- **INFO**: Normal operation progress and statistics
- **ERROR**: Failures that don't stop execution
- **CRITICAL**: Failures that prevent report generation

### Debugging Tips
1. Check CloudWatch Logs for detailed execution traces
2. Verify environment variables are set correctly
3. Confirm IAM permissions for all required AWS services
4. Test SES email sending separately if reports aren't delivered
5. Monitor Cost Explorer API quotas and limits

## Local Development

### Testing Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Configure AWS credentials with appropriate permissions
3. Set environment variables for testing
4. Run individual functions for unit testing

### Docker Testing
1. Build container: `docker build -t cost-analytics .`
2. Run locally: `docker run -e AWS_ACCESS_KEY_ID=... cost-analytics`
3. Test with Lambda Runtime Interface Emulator

This Lambda function provides cost analytics with reporting capabilities, designed for reliability and security in production AWS environments.
