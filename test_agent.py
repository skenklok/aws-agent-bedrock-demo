#!/usr/bin/env python3
"""
Test script for Bedrock Agent with SearchProducts tool.
Usage: python test_agent.py "Find me a gaming chair under $200"
"""

import boto3
import json
import sys
from typing import Dict, Any

def invoke_agent(agent_id: str, agent_alias_id: str, session_id: str, input_text: str, region: str = "eu-west-2") -> Dict[str, Any]:
    """Invoke a Bedrock Agent and return the response."""
    
    # Create Bedrock Agent Runtime client
    bedrock_agent_runtime = boto3.client(
        service_name="bedrock-agent-runtime",
        region_name=region
    )
    
    try:
        # Invoke the agent
        response = bedrock_agent_runtime.invoke_agent(
            agentId=agent_id,
            agentAliasId=agent_alias_id,
            sessionId=session_id,
            inputText=input_text,
            enableTrace=True  # Enable trace to see what's happening
        )
        
        # Process the streaming response
        event_stream = response.get("completion", [])
        full_response = []
        trace_events = []
        
        for event in event_stream:
            if "chunk" in event:
                chunk = event["chunk"]
                if "bytes" in chunk:
                    text = chunk["bytes"].decode("utf-8")
                    full_response.append(text)
            elif "trace" in event:
                trace_events.append(event["trace"])
        
        return {
            "response": "".join(full_response),
            "trace": trace_events
        }
        
    except Exception as e:
        return {"error": str(e)}

def main():
    # Agent configuration
    AGENT_ID = "OF02FISJXK"
    AGENT_ALIAS_ID = "TSTALIASID"
    
    # Get query from command line or use default
    if len(sys.argv) > 1:
        query = sys.argv[1]
    else:
        query = "Find me a good gaming chair under $300"
    
    print(f"\n🔍 Searching for: {query}")
    print("-" * 50)
    
    # Generate a unique session ID
    import time
    session_id = f"test-session-{int(time.time())}"
    
    # Invoke the agent
    result = invoke_agent(
        agent_id=AGENT_ID,
        agent_alias_id=AGENT_ALIAS_ID,
        session_id=session_id,
        input_text=query
    )
    
    if "error" in result:
        print(f"\n❌ Error: {result['error']}")
        
        # Check if it's a rate limit error
        if "TooManyRequestsException" in result["error"] or "rate" in result["error"].lower():
            print("\n💡 Tip: Wait 30-60 seconds before trying again to avoid rate limits.")
            print("   Or request a quota increase for Claude 3 Sonnet in your AWS console.")
    else:
        response_text = result.get("response", "")
        
        if response_text:
            print(f"\n✅ Agent Response:")
            print(response_text)
            
            # Try to parse as JSON array if it looks like product results
            if response_text.strip().startswith("["):
                try:
                    products = json.loads(response_text)
                    print(f"\n📊 Found {len(products)} products:")
                    print("-" * 50)
                    
                    # Sort by price
                    products.sort(key=lambda x: x.get("priceUSD", float("inf")))
                    
                    # Display top 10 results
                    for i, product in enumerate(products[:10], 1):
                        rating = "⭐" * int(product.get("rating", 0))
                        print(f"{i}. {product['title']}")
                        print(f"   💰 ${product['priceUSD']:.2f} | {rating or 'No rating'}")
                        print(f"   🛒 {product['source']}")
                        print(f"   🔗 {product['url'][:60]}...")
                        print()
                except json.JSONDecodeError:
                    pass  # Response might not be JSON
        else:
            print("\n⚠️  No response received. The agent might be experiencing issues.")
            
        # Optionally show trace events for debugging
        if "--debug" in sys.argv and result.get("trace"):
            print("\n🔍 Debug Trace:")
            for event in result["trace"][:3]:  # Show first 3 trace events
                print(json.dumps(event, indent=2)[:500] + "...")

if __name__ == "__main__":
    main()