import json
import os
import logging

# Configure logging
log_level = os.environ.get('LOG_LEVEL', 'INFO')
logger = logging.getLogger()
logger.setLevel(log_level)


def handler(event, context):
    """
    Hello Lambda function
    Returns environment information and greeting
    """
    logger.info(f"Received event: {json.dumps(event)}")
    
    # Get environment variables
    environment = os.environ.get('ENVIRONMENT', 'unknown')
    workstream = os.environ.get('WORKSTREAM', 'unknown')
    app_name = os.environ.get('APP_NAME', 'unknown')
    
    response = {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Hello from Lambda!',
            'environment': environment,
            'workstream': workstream,
            'appName': app_name,
            'functionName': context.function_name,
            'functionVersion': context.function_version,
            'memoryLimit': context.memory_limit_in_mb,
            'remainingTime': context.get_remaining_time_in_millis()
        })
    }
    
    logger.info(f"Response: {json.dumps(response)}")
    return response
