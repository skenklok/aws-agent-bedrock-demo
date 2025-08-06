#!/usr/bin/env python3
"""
Direct Lambda test script for SearchProducts.
This bypasses Bedrock Agent to avoid rate limits during testing.
Usage: python test_lambda_direct.py "gaming chair under $200"
"""

import boto3
import json
import sys

def search_products(query: str, top_k: int = 10, region: str = "eu-west-2"):
    """Call the Lambda function directly."""
    
    # Create Lambda client
    lambda_client = boto3.client("lambda", region_name=region)
    
    # Prepare the payload in Bedrock Agent format
    payload = {
        "messageVersion": "1.0",
        "httpMethod": "POST",
        "apiPath": "/search",
        "requestBody": {
            "content": {
                "application/json": {
                    "properties": [
                        {"name": "query", "type": "string", "value": query},
                        {"name": "top_k", "type": "integer", "value": str(top_k)}
                    ]
                }
            }
        }
    }
    
    print(f"\n🔍 Searching for: {query} (top {top_k} results)")
    print("-" * 70)
    
    try:
        # Invoke Lambda
        response = lambda_client.invoke(
            FunctionName="WebShopAgentDemoStack-SearchProductsFn52BE32AD-EKnzEIDIu9rQ",
            InvocationType="RequestResponse",
            Payload=json.dumps(payload)
        )
        
        # Parse response
        result = json.loads(response["Payload"].read())
        
        if result.get("response", {}).get("httpStatusCode") == 200:
            # Extract the body from the nested response structure
            body_str = result["response"]["responseBody"]["application/json"]["body"]
            products = json.loads(body_str)
            
            print(f"\n✅ Found {len(products)} products!")
            print("=" * 70)
            
            # Sort by price
            products.sort(key=lambda x: x.get("priceUSD", float("inf")))
            
            # Group by price ranges
            under_100 = [p for p in products if p["priceUSD"] < 100]
            under_200 = [p for p in products if 100 <= p["priceUSD"] < 200]
            under_300 = [p for p in products if 200 <= p["priceUSD"] < 300]
            
            if under_100:
                print("\n💎 BEST BUDGET (Under $100):")
                print("-" * 70)
                for p in under_100[:3]:
                    print_product(p)
            
            if under_200:
                print("\n🏆 BEST VALUE ($100-$200):")
                print("-" * 70)
                for p in under_200[:3]:
                    print_product(p)
            
            if under_300:
                print("\n👑 PREMIUM ($200-$300):")
                print("-" * 70)
                for p in under_300[:3]:
                    print_product(p)
                    
        else:
            print(f"\n❌ Error: {result}")
            
    except Exception as e:
        print(f"\n❌ Error invoking Lambda: {str(e)}")

def print_product(product):
    """Pretty print a product."""
    rating = "⭐" * int(product.get("rating", 0)) if product.get("rating", 0) > 0 else "No rating"
    print(f"\n📦 {product['title']}")
    print(f"   💰 ${product['priceUSD']:.2f}")
    print(f"   📊 {rating}")
    print(f"   🛒 {product['source']}")
    print(f"   🔗 {product['url'][:60]}...")

def main():
    # Get query from command line or use default
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = "gaming chair under $300"
    
    # You can also specify top_k as environment variable or second argument
    top_k = 20  # Get more results for better selection
    
    search_products(query, top_k)

if __name__ == "__main__":
    main()