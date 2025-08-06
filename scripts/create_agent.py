#!/usr/bin/env python3
"""Create and configure Amazon Bedrock Agent for web shopping."""
import argparse
import sys
import time
from typing import Dict

import boto3
from botocore.exceptions import ClientError


def get_stack_outputs(stack_name: str) -> Dict[str, str]:
    """Fetch CloudFormation stack outputs."""
    cf = boto3.client("cloudformation")
    try:
        stack = cf.describe_stacks(StackName=stack_name)["Stacks"][0]
        return {o["OutputKey"]: o["OutputValue"] for o in stack.get("Outputs", [])
                if o["OutputKey"] in ["LambdaArn", "AgentRoleArn", "OpenApiS3Url"]}
    except ClientError as e:
        print(f"Error fetching stack: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Create Bedrock Agent")
    parser.add_argument("--stack-name", default="WebShopAgentDemoStack")
    parser.add_argument("--model-id", default="anthropic.claude-3-sonnet-20240229-v1:0")
    parser.add_argument("--alias", default="prod")
    args = parser.parse_args()

    print(f"Creating agent from stack: {args.stack_name}")
    outputs = get_stack_outputs(args.stack_name)
    if len(outputs) != 3:
        print("Missing required stack outputs")
        sys.exit(1)
    
    bedrock = boto3.client("bedrock-agent")
    instruction = ("You are a shopping assistant. Given a user goal, call SearchProducts "
                  "to discover relevant products. Return a JSON array [{title, priceUSD, "
                  "rating, url, source}] sorted by price ASC.")
    
    # Create or get agent
    try:
        resp = bedrock.create_agent(
            agentName="WebShopper",
            agentResourceRoleArn=outputs["AgentRoleArn"],
            foundationModel=args.model_id,
            instruction=instruction
        )
        agent_id = resp["agent"]["agentId"]
        print(f"Created agent: {agent_id}")
    except ClientError as e:
        if "ConflictException" in str(e):
            agents = bedrock.list_agents()["agentSummaries"]
            agent_id = next(a["agentId"] for a in agents if a["agentName"] == "WebShopper")
            print(f"Using existing agent: {agent_id}")
        else:
            raise e
    
    # Create action group
    s3_url = outputs["OpenApiS3Url"]
    # Parse S3 URL: https://s3.region.amazonaws.com/bucket/key or https://bucket.s3.region.amazonaws.com/key
    if ".s3." in s3_url:
        bucket = s3_url.split("//")[1].split(".")[0]
        key = "/".join(s3_url.split("/")[3:])
    else:
        parts = s3_url.split("/")
        bucket = parts[3]
        key = "/".join(parts[4:])
    
    try:
        bedrock.create_agent_action_group(
            agentId=agent_id,
            agentVersion="DRAFT",
            actionGroupName="ShoppingActions",
            description="Search and rank products via Serper.dev",
            actionGroupExecutor={"lambda": outputs["LambdaArn"]},
            apiSchema={"s3": {"s3BucketName": bucket, "s3ObjectKey": key}}
        )
        print("Created action group")
    except ClientError as e:
        if "ConflictException" not in str(e):
            raise e
        print("Action group exists")
    
    # Prepare agent
    bedrock.prepare_agent(agentId=agent_id)
    print("Preparing agent...")
    for _ in range(30):
        if bedrock.get_agent(agentId=agent_id)["agent"]["agentStatus"] == "PREPARED":
            print("Agent prepared")
            break
        time.sleep(2)
    
    # Create alias
    try:
        resp = bedrock.create_agent_alias(agentId=agent_id, agentAliasName=args.alias)
        alias_id = resp["agentAlias"]["agentAliasId"]
        print(f"Created alias: {alias_id}")
    except ClientError as e:
        if "ConflictException" in str(e):
            aliases = bedrock.list_agent_aliases(agentId=agent_id)["agentAliasSummaries"]
            alias_id = next(a["agentAliasId"] for a in aliases if a["agentAliasName"] == args.alias)
            print(f"Using existing alias: {alias_id}")
        else:
            raise e
    
    # Write .env
    with open(".env", "w") as f:
        f.write(f"AGENT_ID={agent_id}\nALIAS_ID={alias_id}\n")
    
    print(f"Success! Configuration written to .env")


if __name__ == "__main__":
    main()