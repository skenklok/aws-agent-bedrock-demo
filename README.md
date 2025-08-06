# AWS Bedrock Agent with Product Search Demo

A complete AWS CDK (Python) application that demonstrates how to build an Amazon Bedrock Agent with a custom Lambda tool for product search functionality. The agent uses Claude 3 Sonnet to understand user queries and calls a Lambda function that searches for products using the Serper.dev Google Shopping API.

## 🚀 Features

- **Amazon Bedrock Agent** with Claude 3 Sonnet for natural language understanding
- **Custom Lambda Tool** that searches products across multiple retailers
- **OpenAPI Specification** for tool description and integration
- **AWS CDK Infrastructure** as code for easy deployment
- **CLI Tools** for testing both the agent and Lambda directly
- **Smart Product Categorization** by price ranges with ratings and sources

## 📋 Prerequisites

- Python 3.9+ 
- AWS CLI configured with appropriate credentials
- AWS CDK CLI installed (`npm install -g aws-cdk`)
- Serper.dev API key (free tier available at https://serper.dev)
- AWS account with Bedrock access enabled in your region

## 🏗️ Architecture

```mermaid
sequenceDiagram
    participant User
    participant CLI/Console
    participant Bedrock Agent
    participant Claude 3 Sonnet
    participant Lambda Function
    participant SSM Parameter Store
    participant Serper API

    User->>CLI/Console: "Find me a gaming chair under $300"
    CLI/Console->>Bedrock Agent: Invoke with input text
    Bedrock Agent->>Claude 3 Sonnet: Process request with tool definitions
    Claude 3 Sonnet->>Claude 3 Sonnet: Understand intent and parameters
    Claude 3 Sonnet->>Bedrock Agent: Return tool invocation decision
    Bedrock Agent->>Lambda Function: Invoke SearchProducts tool
    Lambda Function->>SSM Parameter Store: Get Serper API key
    SSM Parameter Store-->>Lambda Function: Return encrypted key
    Lambda Function->>Serper API: Search products via Google Shopping
    Serper API-->>Lambda Function: Return product results
    Lambda Function-->>Bedrock Agent: Return formatted SearchHit array
    Bedrock Agent->>Claude 3 Sonnet: Process results
    Claude 3 Sonnet->>Bedrock Agent: Format final response
    Bedrock Agent-->>CLI/Console: Return product list
    CLI/Console-->>User: Display results
```

## 🛠️ Setup Instructions

### 1. Clone and Initialize

```bash
# Clone the repository
git clone <repository-url>
cd aws-agent-bedrock-demo

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Serper API Key

1. Get your API key from https://serper.dev
2. After deployment, update the SSM parameter:
```bash
aws ssm put-parameter \
  --name "/serper/key" \
  --value "YOUR_SERPER_API_KEY" \
  --type "SecureString" \
  --overwrite \
  --region YOUR_REGION
```

### 3. Deploy Infrastructure

```bash
# Bootstrap CDK (first time only)
cdk bootstrap

# Deploy the stack
cdk deploy --require-approval never
```

The deployment will output:
- `LambdaArn`: ARN of the SearchProducts Lambda function
- `AgentRoleArn`: IAM role for the Bedrock Agent
- `OpenApiS3Url`: S3 URL of the OpenAPI specification

### 4. Create Bedrock Agent

Since Bedrock Agent creation isn't fully supported via CLI, use the AWS Console:

1. Go to Amazon Bedrock > Agents in the AWS Console
2. Click "Create agent"
3. Configure:
   - **Name**: WebShopper (or your choice)
   - **Model**: Claude 3 Sonnet
   - **Instructions**: 
     ```
     You are a shopping assistant. Given a user goal, call SearchProducts to discover 
     relevant products. Return a JSON array [{title, priceUSD, rating, url, source}] 
     sorted by price ASC.
     ```
4. In "Action groups":
   - Click "Add action group"
   - **Name**: ShoppingActions
   - **Lambda function**: Select the deployed SearchProductsFn
   - **API schema**: Use the S3 URL from the stack outputs
5. Select the `AgentRole` from the stack outputs
6. Click "Create" then "Prepare"

### 5. Manual Lambda Deployment (if Docker not available)

If you don't have Docker installed:

```bash
# Create deployment directory
mkdir -p lambda-deployment

# Install Lambda dependencies
pip install -r lambda/requirements.txt -t lambda-deployment/

# Copy Lambda code
cp lambda/*.py lambda-deployment/

# Redeploy
cdk deploy --require-approval never
```

## 📖 Usage

### CLI Tools

The repository includes several CLI tools for testing:

#### 1. Direct Lambda Search (No rate limits)
```bash
# Using the Python script
python test_lambda_direct.py "gaming chair under $300"

# Using the shell shortcut
./search.sh "mechanical keyboard under $100"
```

#### 2. Bedrock Agent Test (Subject to rate limits)
```bash
# Basic test
python test_agent.py "Find me a good office chair"

# With debug trace
python test_agent.py "wireless headphones" --debug
```

### Example Queries

- "gaming chair under $300"
- "4K monitor under $500"
- "mechanical keyboard under $100"
- "ergonomic office chair under $200"
- "wireless mouse under $50"

### Output Format

Products are returned as JSON with the following structure:
```json
{
  "title": "Product Name",
  "url": "https://...",
  "priceUSD": 99.99,
  "rating": 4.5,
  "source": "Retailer Name"
}
```

Results are automatically sorted by price and categorized into:
- 💎 **Best Budget** (lowest price tier)
- 🏆 **Best Value** (mid-price tier)  
- 👑 **Premium** (higher-price tier)

## 🔧 Troubleshooting

### Rate Limiting
- **Error**: "Your request rate is too high"
- **Solution**: Wait 30-60 seconds between requests or request a quota increase for Claude 3 Sonnet

### Access Denied
- **Error**: "Access denied while invoking Lambda"
- **Solution**: Ensure the agent's IAM role is correctly assigned and click "Prepare" in the console

### Lambda Timeout
- **Error**: "Task timed out"
- **Solution**: The Lambda timeout is set to 30 seconds; ensure your Serper API key is valid

### Missing OpenAPI Description
- **Error**: "'description' is missing for path"
- **Solution**: Redeploy the stack and update the agent's API schema S3 URL

## 📁 Project Structure

```
aws-agent-bedrock-demo/
├── aws_agent_bedrock_demo/
│   └── web_shop_agent_demo_stack.py  # CDK infrastructure
├── lambda/
│   ├── search_products.py            # Lambda function code
│   └── requirements.txt              # Lambda dependencies
├── scripts/
│   └── create_agent.py              # Agent creation helper (optional)
├── openapi.yml                      # OpenAPI specification
├── test_agent.py                    # Bedrock Agent CLI test
├── test_lambda_direct.py           # Direct Lambda test
├── search.sh                       # Quick search script
├── app.py                         # CDK app entry point
├── requirements.txt               # Project dependencies
└── README.md                     # This file
```

## 🔒 Security Considerations

- Serper API key is stored encrypted in AWS SSM Parameter Store
- Lambda function has minimal permissions (only SSM GetParameter)
- Agent role has scoped permissions for Lambda and Bedrock model invocation
- No sensitive data is hardcoded in the repository

## 📈 Cost Optimization

- Lambda function has 128MB memory allocation (sufficient for API calls)
- 30-second timeout prevents runaway executions
- Direct Lambda testing bypasses Bedrock pricing during development
- Consider caching frequently searched products to reduce API calls

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Ensure no sensitive data is committed
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Amazon Bedrock for the agent orchestration platform
- Anthropic for Claude 3 Sonnet model
- Serper.dev for the Google Shopping API access