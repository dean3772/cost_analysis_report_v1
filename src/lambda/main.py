"""
AWS Cost Analytics Lambda Function

This Lambda function provides cost analysis for AWS Organizations.
It performs the following operations:
1. Retrieves all AWS accounts from the organization structure
2. Fetches cost data for each account from AWS Cost Explorer
3. Analyzes spending patterns at both account and organizational unit levels
4. Generates visualizations (charts) showing cost trends over time
5. Creates CSV reports with detailed cost breakdowns
6. Sends professional HTML email reports with embedded charts and attachments

The function is designed to run on a scheduled basis (typically weekly) and
provides automated cost visibility across large AWS Organizations.
"""

# Standard library imports for core functionality
import os  # Environment variable access
import csv  # CSV file generation for cost data exports
import logging  # Logging for debugging and monitoring
from datetime import datetime, timedelta  # Date/time calculations for cost periods
from typing import List, Dict, Any, Optional  # Type hints for better code clarity

# AWS SDK for interacting with AWS services
import boto3  # Primary AWS SDK for Python

# Data processing and analysis libraries
import pandas as pd  # Data manipulation and analysis

# Visualization libraries for generating cost charts
import matplotlib.pyplot as plt  # Core plotting functionality
import seaborn as sns  # Statistical data visualization (builds on matplotlib)

# Date utilities for complex date calculations
from dateutil.relativedelta import relativedelta  # More flexible date arithmetic

# Email composition libraries for report delivery
from email.mime.text import MIMEText  # HTML email content
from email.mime.image import MIMEImage  # Embedded chart images
from email.mime.application import MIMEApplication  # CSV file attachments
from email.mime.multipart import MIMEMultipart  # Multi-part email structure

# AWS SDK exception handling
from botocore.exceptions import ClientError, BotoCoreError

# Configure logging for debugging and monitoring
# This ensures all function activities are logged to CloudWatch
logging.basicConfig(
    level=logging.INFO,  # Log INFO level and above (INFO, WARNING, ERROR, CRITICAL)
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'  # Timestamp, logger name, level, message
)
logger = logging.getLogger(__name__)  # Create logger instance for this module

# Environment variable configuration - allows runtime customization without code changes
# These values are set in the Terraform configuration and passed to the Lambda function
COST_THRESHOLD = float(os.environ.get('COST_THRESHOLD', '500'))  # Minimum cost to include in reports (USD)
REGION = os.environ.get('AWS_REGION', 'eu-west-1')  # AWS region for API calls
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'noreply@example.com')  # SES verified sender email
RECIPIENT_EMAILS = os.environ.get('RECIPIENT_EMAILS', '').split(',')  # Comma-separated list of report recipients
MONTHS_TO_ANALYZE = int(os.environ.get('MONTHS_TO_ANALYZE', '3'))  # Historical analysis period

# Initialize AWS service clients for API interactions
# These clients use the Lambda execution role's permissions to access AWS services
try:
    # AWS Organizations client - used to discover account structure and organizational units
    # Requires permissions: organizations:ListAccounts, organizations:ListRoots, etc.
    org_client = boto3.client('organizations', region_name=REGION)
    
    # AWS Cost Explorer client - used to retrieve billing and cost data
    # Requires permissions: ce:GetCostAndUsage, ce:GetUsageReport, etc.
    # Note: Cost Explorer APIs are only available in us-east-1, but boto3 handles this automatically
    ce_client = boto3.client('ce', region_name=REGION)
    
    # Amazon SES client - used to send email reports
    # Requires permissions: ses:SendRawEmail, ses:SendEmail
    # Note: Sender email must be verified in SES before use
    ses_client = boto3.client('ses', region_name=REGION)
    
    # Get the organization root ID - this is the top-level container for all accounts
    # We need this to traverse the organizational structure and find all accounts/OUs
    # This call validates that we have proper Organizations access
    root_response = org_client.list_roots()
    root_id = root_response['Roots'][0]['Id']  # There's always exactly one root in an organization
    logger.info(f"Successfully initialized AWS clients. Organization root ID: {root_id}")
    
except ClientError as e:
    # Handle specific AWS API errors (permissions, service limits, etc.)
    error_code = e.response['Error']['Code']
    error_message = e.response['Error']['Message']
    logger.error(f"AWS API error during client initialization: {error_code} - {error_message}")
    raise
except Exception as e:
    # Handle any other initialization errors (network, configuration, etc.)
    logger.error(f"Failed to initialize AWS clients: {str(e)}")
    raise


def lambda_handler(event, context):
    """
    Main Lambda handler function - entry point for AWS cost analytics processing
    
    This function orchestrates the entire cost analysis workflow:
    1. Retrieves all AWS accounts from the organization
    2. Fetches cost data for each account over the specified time period
    3. Performs account-level analysis and generates visualizations
    4. Performs organizational unit (OU) level analysis and aggregation
    5. Creates CSV reports and chart visualizations
    6. Sends email reports to configured recipients
    
    Args:
        event (dict): Lambda event data (from CloudWatch Events trigger)
        context (object): Lambda runtime context information
    
    Returns:
        dict: HTTP-style response with statusCode and body
              - 200: Success with summary message
              - 500: Error with error details
    """
    try:
        logger.info("=== Starting AWS Cost Analytics Lambda execution ===")
        logger.info(f"Lambda request ID: {context.aws_request_id}")
        logger.info(f"Remaining time: {context.get_remaining_time_in_millis()}ms")
        
        # Phase 1: Account-level cost analysis
        # This analyzes individual AWS account spending patterns
        logger.info("Phase 1: Starting account-level cost analysis")
        
        # Retrieve all accounts in the AWS Organization
        accounts = get_accounts()
        logger.info(f"Found {len(accounts)} accounts to analyze")
        
        # Fetch cost data for each account over the configured time period
        data_accounts = create_data_accounts(accounts)
        logger.info(f"Retrieved cost data for {len(data_accounts)} accounts")
        
        # Convert raw cost data into a structured DataFrame for analysis
        df_accounts = create_dataframe_accounts(data_accounts)
        
        # Generate line chart visualization showing account cost trends
        png_file_accounts = create_plot_accounts(df_accounts)
        logger.info(f"Generated account cost visualization: {png_file_accounts}")
        
        # Export account cost data to CSV format for detailed analysis
        csv_file_accounts = save_to_csv_accounts(data_accounts)
        logger.info(f"Generated account cost CSV: {csv_file_accounts}")
        
        # Phase 2: Organizational Unit (OU) level analysis
        # This aggregates costs by business units/departments
        logger.info("Phase 2: Starting OU-level cost analysis")
        
        # Get organizational structure with all OUs and their associated accounts
        ou_info = get_ou_info()
        logger.info(f"Found {len(ou_info)} organizational units to analyze")
        
        # Calculate date range for OU analysis (12 months of data)
        today = datetime.now()
        start_date = today - relativedelta(months=11)  # 11 months back + current month = 12 months
        logger.info(f"Analyzing OU costs from {start_date.strftime('%Y-%m-%d')} to {today.strftime('%Y-%m-%d')}")
        
        # Fetch monthly cost data for OU analysis
        cost_data = get_cost_by_time_period_ous(ce_client, start_date, today)
        
        # Calculate aggregated costs for each OU based on their member accounts
        calculate_ou_cost(ou_info, cost_data)
        
        # Generate CSV report for OU cost data
        csv_file_ous = generate_csv_ous(ou_info)
        logger.info(f"Generated OU cost CSV: {csv_file_ous}")
        
        # Create line chart visualization for OU cost trends
        png_file_ous = create_seaborn_chart_ous(ou_info)
        logger.info(f"Generated OU cost visualization: {png_file_ous}")
        
        # Phase 3: Email report delivery
        # Send HTML email with embedded charts and CSV attachments
        logger.info("Phase 3: Sending email report to recipients")
        logger.info(f"Recipients: {', '.join(RECIPIENT_EMAILS)}")
        
        send_email_with_attachments_ses(
            png_file_ous, csv_file_ous, 
            png_file_accounts, csv_file_accounts, 
            RECIPIENT_EMAILS
        )
        
        logger.info("=== AWS Cost Analytics Lambda execution completed successfully ===")
        return {
            'statusCode': 200,
            'body': 'Cost analytics report generated and sent successfully'
        }
        
    except Exception as e:
        # Log the full error details for debugging
        logger.error(f"Lambda execution failed: {str(e)}")
        logger.error(f"Error type: {type(e).__name__}")
        
        # Return error response
        return {
            'statusCode': 500,
            'body': f'Error: {str(e)}'
        }


def get_accounts() -> List[Dict[str, Any]]:
    """
    Retrieve all AWS accounts in the organization using pagination.
    
    This function calls the AWS Organizations API to get a complete list of all accounts
    that are part of the organization. It handles pagination automatically since AWS
    may return results in multiple pages if there are many accounts.
    
    Returns:
        List[Dict[str, Any]]: List of account dictionaries containing account details
                              like Id, Name, Email, Status, etc.
    
    Raises:
        Exception: If the Organizations API call fails or access is denied
    """
    try:
        # Initialize empty list to store all accounts from all pages
        accounts = []
        # Token for pagination - starts as None for first request
        next_token = None
        
        # Loop through all pages of results until no more pages exist
        while True:
            # Check if we have a pagination token from previous request
            if next_token:
                # Request next page using the token
                response = org_client.list_accounts(NextToken=next_token)
            else:
                # First request - no token needed
                response = org_client.list_accounts()
            
            # Add all accounts from this page to our master list
            # The 'Accounts' key contains the actual account data
            accounts.extend(response['Accounts'])
            
            # Check if there are more pages by looking for NextToken
            next_token = response.get('NextToken')
            
            # If no NextToken, we've retrieved all accounts
            if not next_token:
                break
                
        # Log successful retrieval with count for monitoring
        logger.info(f"Retrieved {len(accounts)} accounts")
        return accounts
        
    except Exception as e:
        # Log the specific error for debugging
        logger.error(f"Failed to get accounts: {e}")
        # Re-raise the exception so calling code can handle it
        raise


def get_total_cost_accounts(ce, start: str, end: str, account_id: str) -> str:
    """
    Retrieve the total cost for a specific AWS account during a given time period.
    
    This function calls the AWS Cost Explorer API to get cost data for a single account.
    It filters out credits and refunds to show only actual spending. The cost is
    returned as an unblended cost, which represents the actual amount charged.
    
    Args:
        ce: Boto3 Cost Explorer client instance
        start (str): Start date in YYYY-MM-DD format
        end (str): End date in YYYY-MM-DD format  
        account_id (str): AWS account ID to get costs for
    
    Returns:
        str: Total cost amount as a string (e.g., "1234.56"), or "0" if no data/error
    """
    try:
        # Call AWS Cost Explorer API to get cost and usage data
        response = ce.get_cost_and_usage(
            # Define the time period for cost analysis
            TimePeriod={
                'Start': start,  # Start date (inclusive)
                'End': end       # End date (exclusive)
            },
            # Request monthly granularity (could be DAILY or YEARLY)
            Granularity='MONTHLY',
            # Request unblended cost metric (actual charges, not amortized)
            Metrics=['UnblendedCost'],
            # Apply filters to get specific account data and exclude credits/refunds
            Filter={
                # Use AND logic to combine multiple filter conditions
                "And": [
                    {
                        # Filter by specific account ID using LINKED_ACCOUNT dimension
                        'Dimensions': {
                            'Key': 'LINKED_ACCOUNT',    # AWS dimension for account filtering
                            'Values': [account_id]       # List of account IDs (just one in our case)
                        }
                    },
                    {
                        # Exclude credits and refunds using NOT logic
                        "Not": {
                            "Dimensions": {
                                "Key": "RECORD_TYPE",           # AWS dimension for record type
                                "Values": ["Credit", "Refund"]  # Exclude these record types
                            }
                        }
                    }
                ]
            }
        )
        
        # Check if we got valid results from the API
        # ResultsByTime is an array of time periods, we want the first (and only) one
        if response['ResultsByTime'] and response['ResultsByTime'][0]['Total']:
            # Extract the actual cost amount from the nested response structure
            # Path: ResultsByTime[0] -> Total -> UnblendedCost -> Amount
            return response['ResultsByTime'][0]['Total']['UnblendedCost']['Amount']
        
        # Return "0" if no cost data found (account had no charges in this period)
        return '0'
        
    except Exception as e:
        # Log the error with account ID for debugging purposes
        logger.error(f"Failed to get cost for account {account_id}: {e}")
        # Return "0" on error so the analysis can continue with other accounts
        return '0'


def create_data_accounts(accounts: List[Dict[str, Any]]) -> List[List[str]]:
    """
    Build a comprehensive dataset of account costs across multiple months.
    
    This function iterates through all organization accounts and retrieves cost data
    for each month in the analysis period. It applies the cost threshold filter to
    focus on accounts with significant spending, reducing noise in reports.
    
    Args:
        accounts (List[Dict[str, Any]]): List of account dictionaries from Organizations API
    
    Returns:
        List[List[str]]: List of [month, account_id, account_name, cost] records
                         Only includes account-months above the cost threshold
    """
    # Initialize empty list to store all account-month cost records
    data_accounts = []
    # Get current date/time for calculating historical months
    now = datetime.now()
    
    # Process each account in the organization
    for account in accounts:
        # Extract account identifiers from the Organizations API response
        account_id = account['Id']      # AWS account ID (12-digit number)
        account_name = account['Name']  # Human-readable account name
        
        # Analyze costs for the specified number of months
        # Loop from 1 to MONTHS_TO_ANALYZE (e.g., 1, 2, 3 for last 3 months)
        for i in range(1, MONTHS_TO_ANALYZE + 1):
            # Calculate the target month for analysis
            # Start with current date, subtract (i-1) months, then go to first day of that month
            calc_date = (now - relativedelta(months=i-1)).replace(day=1) - timedelta(days=1)
            
            # Format dates for AWS Cost Explorer API
            # Start date: First day of the month (YYYY-MM-01)
            start = f"{calc_date.year}-{calc_date.month:02d}-01"
            # End date: Last day of the month (YYYY-MM-DD)
            end = f"{calc_date.year}-{calc_date.month:02d}-{calc_date.day:02d}"
            
            # Retrieve cost data for this account and month
            # This calls the Cost Explorer API and handles errors gracefully
            total_cost = get_total_cost_accounts(ce_client, start, end, account_id)
            
            # Apply cost threshold filter to reduce noise in reports
            # Only include account-months that exceed the configured threshold
            if float(total_cost) >= COST_THRESHOLD:
                # Add this record to our dataset: [month, account_id, name, cost]
                data_accounts.append([start, account_id, account_name, total_cost])
    
    # Log the number of records created for monitoring and debugging
    logger.info(f"Created data for {len(data_accounts)} account-month combinations above threshold")
    return data_accounts


def create_dataframe_accounts(data_accounts: List[List[str]]) -> pd.DataFrame:
    """
    Convert raw account cost data into a structured pandas DataFrame for analysis.
    
    This function takes the list of account cost records and creates a properly
    typed DataFrame with datetime indexing and numeric cost values. This enables
    efficient data analysis, filtering, and visualization operations.
    
    Args:
        data_accounts (List[List[str]]): Raw data as [month, account_id, name, cost] records
    
    Returns:
        pd.DataFrame: Structured DataFrame with proper data types and sorting
    """
    # Create DataFrame from raw data with descriptive column names
    # Each row represents one account's cost for one month
    df_accounts = pd.DataFrame(data_accounts, columns=['Month', 'AccountId', 'AccountName', 'TotalCost'])
    
    # Convert cost column from string to float for mathematical operations
    # This enables calculations like sum, average, and comparison operations
    df_accounts['TotalCost'] = df_accounts['TotalCost'].astype(float)
    
    # Convert month column from string to datetime for proper time-series handling
    # This enables chronological sorting and time-based filtering
    df_accounts['Month'] = pd.to_datetime(df_accounts['Month'])
    
    # Sort by month to ensure chronological order for visualizations
    # This is important for line charts to display trends correctly
    df_accounts = df_accounts.sort_values(by='Month')
    
    return df_accounts


def create_plot_accounts(df_accounts: pd.DataFrame) -> str:
    """
    Generate a professional line chart visualization of account cost trends over time.
    
    This function creates a multi-series line plot showing how each account's costs
    have changed over the analysis period. The chart uses professional styling
    suitable for executive presentations and includes proper formatting for
    currency values and readable legends.
    
    Args:
        df_accounts (pd.DataFrame): DataFrame with Month, AccountName, and TotalCost columns
    
    Returns:
        str: File path to the saved PNG chart image
    """
    # Create a large figure with professional dimensions (15x8 inches)
    # This size works well for email embedding and presentation slides
    fig, ax = plt.subplots(figsize=(15, 8))
    
    # Generate multi-series line plot using seaborn for enhanced styling
    # x='Month': Time axis showing the analysis period
    # y='TotalCost': Cost values for each account
    # hue='AccountName': Different color line for each account
    # linewidth=3: Thick lines for better visibility in emails
    sns.lineplot(x='Month', y='TotalCost', hue='AccountName', data=df_accounts, ax=ax, linewidth=3)
    
    # Rotate x-axis labels to prevent overlap with month names
    # 45-degree rotation provides good readability while saving space
    plt.xticks(rotation=45)
    
    # Set professional axis labels with appropriate font sizes
    plt.xlabel('Month', fontsize=12)           # X-axis label
    plt.ylabel('Total Cost (USD)', fontsize=12) # Y-axis label with currency indication
    
    # Create a professional title with larger, bold font
    plt.title('AWS Account Costs Over Time', fontsize=14, fontweight='bold')
    
    # Add subtle grid lines to improve data readability
    # alpha=0.3 makes grid visible but not distracting
    ax.grid(True, alpha=0.3)
    
    # Format y-axis values as currency with thousands separators
    # Lambda function converts numbers like 1234.56 to "$1,235"
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    
    # Position legend outside the plot area to avoid covering data
    # bbox_to_anchor=(1.05, 1) places it to the right of the plot
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    
    # Save the chart as a high-quality PNG image
    png_file_accounts = "/tmp/accounts_costs.png"  # Lambda tmp directory
    # bbox_inches='tight' ensures legend is included in saved image
    # dpi=300 provides high resolution for professional appearance
    fig.savefig(png_file_accounts, bbox_inches='tight', dpi=300)
    
    # Close the figure to free memory (important in Lambda environment)
    plt.close()
    
    # Return the PNG file path for use in email attachment/embedding
    return png_file_accounts


def create_csv_accounts(data_accounts: List[List[str]]) -> str:
    """
    Generate a CSV file containing detailed account cost data for external analysis.
    
    This function creates a comma-separated values file that can be opened in
    spreadsheet applications like Excel or Google Sheets. The CSV format allows
    stakeholders to perform additional analysis, create pivot tables, or integrate
    the data with other business intelligence tools.
    
    Args:
        data_accounts (List[List[str]]): Raw account cost data as nested lists
                                        Format: [date, account_id, account_name, cost]
    
    Returns:
        str: File path to the created CSV file in Lambda's temporary directory
    """
    # Define the output file path in Lambda's temporary directory
    # /tmp is the only writable directory in Lambda execution environment
    csv_file_accounts = "/tmp/accounts_costs.csv"
    
    # Open the file for writing with proper CSV handling
    # newline='' prevents extra blank lines between rows on Windows systems
    with open(csv_file_accounts, 'w', newline='') as csv_file:
        # Create a CSV writer object to handle proper formatting and escaping
        writer = csv.writer(csv_file)
        
        # Write the header row with descriptive column names
        # These headers make the CSV self-documenting and user-friendly
        writer.writerow(["Date", "Account ID", "Account Name", "Total Cost"])
        
        # Write all the account cost data rows
        # writerows() efficiently writes multiple rows at once
        writer.writerows(data_accounts)
    
    # Return the file path so it can be used for email attachment
    return csv_file_accounts


def get_cost_by_time_period_ous(ce_client, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
    """
    Retrieve cost data for organizational units over a specified time period.
    
    This function calls the AWS Cost Explorer API to get cost data grouped by
    linked accounts, which can then be aggregated by organizational unit.
    It excludes credits and refunds to show only actual spending.
    
    Args:
        ce_client: Boto3 Cost Explorer client instance
        start_date (datetime): Start date for cost analysis
        end_date (datetime): End date for cost analysis
    
    Returns:
        List[Dict[str, Any]]: Cost data results by time period
    
    Raises:
        Exception: If the Cost Explorer API call fails
    """
    try:
        # Call AWS Cost Explorer API to get cost and usage data
        response = ce_client.get_cost_and_usage(
            # Define the time period for cost analysis
            TimePeriod={
                'Start': start_date.strftime('%Y-%m-%d'),  # Format datetime as YYYY-MM-DD string
                'End': end_date.strftime('%Y-%m-%d')       # Format datetime as YYYY-MM-DD string
            },
            # Request monthly granularity for the analysis
            Granularity='MONTHLY',
            # Request unblended cost metric (actual charges)
            Metrics=['UnblendedCost'],
            # Group results by linked account to enable OU aggregation
            GroupBy=[{'Type': 'DIMENSION', 'Key': 'LINKED_ACCOUNT'}],
            # Filter to exclude credits and refunds from cost calculations
            Filter={
                "Not": {
                    "Dimensions": {
                        "Key": "RECORD_TYPE",           # AWS dimension for record type
                        "Values": ["Credit", "Refund"]  # Exclude these record types
                    }
                }
            }
        )
        # Return the time-series cost data from the API response
        return response['ResultsByTime']
        
    except Exception as e:
        # Log the specific error for debugging purposes
        logger.error(f"Failed to get OU cost data: {e}")
        # Re-raise the exception so calling code can handle it
        raise


def get_ous(org_client) -> List[Dict[str, Any]]:
    """Get all organizational units"""
    try:
        response = org_client.list_organizational_units_for_parent(ParentId=root_id)
        ous = response['OrganizationalUnits']
        
        while 'NextToken' in response:
            response = org_client.list_organizational_units_for_parent(
                ParentId=root_id,
                NextToken=response['NextToken']
            )
            ous.extend(response['OrganizationalUnits'])
        
        return ous
        
    except Exception as e:
        logger.error(f"Failed to get OUs: {e}")
        raise


def get_all_accounts_for_ou(ou_id: str) -> List[Dict[str, str]]:
    """Get all accounts under an organizational unit (recursive)"""
    accounts = []
    
    try:
        # Get direct accounts
        direct_response = org_client.list_accounts_for_parent(ParentId=ou_id)
        accounts.extend([
            {'name': account['Name'], 'id': account['Id']} 
            for account in direct_response['Accounts']
        ])
        
        # Get accounts from child OUs
        child_response = org_client.list_children(ParentId=ou_id, ChildType='ORGANIZATIONAL_UNIT')
        for child in child_response['Children']:
            if child['Type'] == 'ORGANIZATIONAL_UNIT':
                child_accounts = get_all_accounts_for_ou(child['Id'])
                accounts.extend(child_accounts)
        
        return accounts
        
    except Exception as e:
        logger.error(f"Failed to get accounts for OU {ou_id}: {e}")
        return []


def get_ou_info() -> List[Dict[str, Any]]:
    """Get organizational unit information with accounts"""
    ous = get_ous(org_client)
    ou_info = []
    
    for ou in ous:
        accounts = get_all_accounts_for_ou(ou['Id'])
        ou_dict = {
            'ou_name': ou['Name'],
            'ou_id': ou['Id'],
            'ou_accounts': accounts,
            'ou_costs': {}
        }
        ou_info.append(ou_dict)
    
    logger.info(f"Retrieved {len(ou_info)} organizational units")
    return ou_info


def calculate_ou_cost(ou_info: List[Dict[str, Any]], cost_data: List[Dict[str, Any]]):
    """Calculate costs for each organizational unit"""
    for result in cost_data:
        month_str = result['TimePeriod']['Start'][:7]  # YYYY-MM format
        
        for group in result['Groups']:
            linked_account_id = group['Keys'][0]
            cost = float(group['Metrics']['UnblendedCost']['Amount'])
            
            # Find which OU this account belongs to
            for ou in ou_info:
                for account in ou['ou_accounts']:
                    if account['id'] == linked_account_id:
                        if month_str not in ou['ou_costs']:
                            ou['ou_costs'][month_str] = cost
                        else:
                            ou['ou_costs'][month_str] += cost
                        break


def generate_csv_ous(ou_info: List[Dict[str, Any]]) -> str:
    """Generate CSV file for OU costs"""
    rows = []
    today = datetime.now()
    start_date = today - relativedelta(months=11)
    
    for ou in ou_info:
        for i in range(12):
            month_date = start_date + relativedelta(months=i)
            month_str = month_date.strftime("%B %Y")
            month_key = month_date.strftime("%Y-%m")
            cost = ou['ou_costs'].get(month_key, 0)
            rows.append({'OU Name': ou['ou_name'], 'Month': month_str, 'Cost': cost})
    
    df = pd.DataFrame(rows)
    csv_file_path = '/tmp/ou_costs.csv'
    df.to_csv(csv_file_path, index=False)
    
    return csv_file_path


def create_seaborn_chart_ous(ou_info: List[Dict[str, Any]]) -> str:
    """Create visualization for OU costs"""
    rows = []
    today = datetime.now()
    start_date = today - relativedelta(months=11)
    
    for ou in ou_info:
        for i in range(12):
            month_date = start_date + relativedelta(months=i)
            month_str = month_date.strftime("%B %Y")
            month_key = month_date.strftime("%Y-%m")
            cost = ou['ou_costs'].get(month_key, 0)
            rows.append({'OU Name': ou['ou_name'], 'Month': month_str, 'Cost': cost})
    
    df = pd.DataFrame(rows)
    
    # Filter for significant OUs (customize as needed)
    significant_ous = df.groupby('OU Name')['Cost'].sum().nlargest(10).index
    df_filtered = df[df['OU Name'].isin(significant_ous)]
    
    plt.figure(figsize=(16, 10))
    ax = sns.lineplot(data=df_filtered, x='Month', y='Cost', hue='OU Name', linewidth=2)
    ax.set_xlabel('Month', fontsize=14)
    ax.set_ylabel('Cost (USD)', fontsize=14)
    ax.set_title('Monthly Cost by Organizational Unit', fontsize=16, fontweight='bold')
    
    plt.xticks(rotation=45)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    
    png_file_path = '/tmp/ou_costs.png'
    plt.savefig(png_file_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    return png_file_path


def send_email_with_attachments_ses(png_file_ous: str, csv_file_ous: str, 
                                   png_file_accounts: str, csv_file_accounts: str, 
                                   recipient_emails: List[str]):
    """Send email with cost analysis attachments"""
    try:
        # Create multipart message
        msg = MIMEMultipart('related')
        msg['Subject'] = f'AWS Cost Analytics Report - {datetime.now().strftime("%Y-%m-%d")}'
        msg['From'] = SENDER_EMAIL
        msg['To'] = ', '.join(recipient_emails)
        
        # HTML email body
        html = f"""
        <html>
            <body>
                <h2>AWS Cost Analytics Report</h2>
                <p>Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")}</p>
                <p>This report contains cost analysis for your AWS Organization:</p>
                <ul>
                    <li><strong>Account-level costs:</strong> Individual account spending over time</li>
                    <li><strong>Organizational Unit costs:</strong> Aggregated spending by OU</li>
                </ul>
                
                <h3>Organizational Unit Costs</h3>
                <img src="cid:ou_costs.png" style="max-width: 100%; height: auto;">
                
                <h3>Account-level Costs</h3>
                <img src="cid:account_costs.png" style="max-width: 100%; height: auto;">
                
                <p>Please find the detailed CSV reports attached.</p>
                <p><em>Cost threshold: ${COST_THRESHOLD} | Analysis period: {MONTHS_TO_ANALYZE} months</em></p>
            </body>
        </html>
        """
        
        msg_html = MIMEText(html, 'html')
        msg.attach(msg_html)
        
        # Attach images
        with open(png_file_ous, 'rb') as f:
            img_data = f.read()
        img_attachment = MIMEImage(img_data, _subtype='png')
        img_attachment.add_header('Content-ID', '<ou_costs.png>')
        msg.attach(img_attachment)
        
        with open(png_file_accounts, 'rb') as f:
            img_data = f.read()
        img_attachment = MIMEImage(img_data, _subtype='png')
        img_attachment.add_header('Content-ID', '<account_costs.png>')
        msg.attach(img_attachment)
        
        # Attach CSV files
        with open(csv_file_ous, 'rb') as f:
            csv_data = f.read()
        csv_attachment = MIMEApplication(csv_data, _subtype='csv')
        csv_attachment.add_header('Content-Disposition', 'attachment', filename='ou_costs.csv')
        msg.attach(csv_attachment)
        
        with open(csv_file_accounts, 'rb') as f:
            csv_data = f.read()
        csv_attachment = MIMEApplication(csv_data, _subtype='csv')
        csv_attachment.add_header('Content-Disposition', 'attachment', filename='account_costs.csv')
        msg.attach(csv_attachment)
        
        # Send email
        response = ses_client.send_raw_email(
            Source=SENDER_EMAIL,
            Destinations=recipient_emails,
            RawMessage={'Data': msg.as_string()}
        )
        
        logger.info(f"Email sent successfully. Message ID: {response['MessageId']}")
        return response
        
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        raise
