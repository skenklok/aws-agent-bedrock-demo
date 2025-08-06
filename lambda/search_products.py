"""Lambda function for searching products using Serper.dev Google Shopping API."""
import json
import os
import re
from typing import Any, Dict, List

import boto3
import requests


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Handle product search requests via Serper.dev API."""
    try:
        print(f"Received event: {json.dumps(event)}")
        
        # Parse Bedrock Agent request format
        # The request body comes as properties array
        request_body_json = event.get("requestBody", {}).get("content", {}).get("application/json", {})
        properties = request_body_json.get("properties", [])
        
        # Convert parameter array to dictionary
        params = {}
        for param in properties:
            params[param.get("name")] = param.get("value")
        
        query = params.get("query")
        if not query:
            return {
                "response": {
                    "actionGroup": event.get("actionGroup", ""),
                    "apiPath": event.get("apiPath", "/search"),
                    "httpMethod": event.get("httpMethod", "POST"),
                    "httpStatusCode": 400,
                    "responseBody": {
                        "application/json": {
                            "body": json.dumps({"error": "query is required"})
                        }
                    }
                }
            }
        
        top_k = int(params.get("top_k", "10"))
        print(f"Searching for: {query} (top_k={top_k})")
        
        # Get API key from SSM
        ssm = boto3.client("ssm")
        param_name = os.environ.get("SERPER_KEY", "/serper/key")
        api_key = ssm.get_parameter(Name=param_name, WithDecryption=True)["Parameter"]["Value"]
        
        # Call Serper API
        response = requests.post(
            "https://google.serper.dev/shopping",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": query, "num": top_k}
        )
        
        if response.status_code != 200:
            print(f"Serper API error: {response.status_code} - {response.text}")
            return {
                "statusCode": 502,
                "body": json.dumps({"error": f"External API error: {response.status_code}"})
            }
        
        # Parse results
        data = response.json()
        shopping_results = data.get("shopping", [])
        search_hits: List[Dict[str, Any]] = []
        
        for item in shopping_results:
            # Extract and clean price
            price_str = item.get("price", "")
            price_match = re.search(r"[\d,]+\.?\d*", price_str)
            if not price_match:
                continue  # Skip items without valid price
            
            price_usd = float(price_match.group().replace(",", ""))
            
            search_hit = {
                "title": item.get("title", ""),
                "url": item.get("link", ""),
                "priceUSD": price_usd,
                "rating": item.get("rating", 0) or 0,
                "source": item.get("source", "")
            }
            search_hits.append(search_hit)
        
        print(f"Found {len(search_hits)} products")
        # Bedrock expects the response in a specific format
        return {
            "response": {
                "actionGroup": event.get("actionGroup", ""),
                "apiPath": event.get("apiPath", "/search"),
                "httpMethod": event.get("httpMethod", "POST"),
                "httpStatusCode": 200,
                "responseBody": {
                    "application/json": {
                        "body": json.dumps(search_hits, separators=(",", ":"))
                    }
                }
            }
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            "response": {
                "actionGroup": event.get("actionGroup", ""),
                "apiPath": event.get("apiPath", "/search"),
                "httpMethod": event.get("httpMethod", "POST"),
                "httpStatusCode": 502,
                "responseBody": {
                    "application/json": {
                        "body": json.dumps({"error": str(e)})
                    }
                }
            }
        }