# AWS Bedrock Agent Product Search - Technical Documentation

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Component Details](#component-details)
3. [Data Flow](#data-flow)
4. [API Specifications](#api-specifications)
5. [Security Model](#security-model)
6. [Deployment Process](#deployment-process)
7. [Troubleshooting Guide](#troubleshooting-guide)

## Architecture Overview

### High-Level Architecture

```mermaid
graph TB
    subgraph "User Interface"
        A[CLI Tools]
        B[AWS Console]
    end
    
    subgraph "AWS Bedrock"
        C[Bedrock Agent]
        D[Claude 3 Sonnet]
    end
    
    subgraph "AWS Lambda"
        E[SearchProducts Function]
    end
    
    subgraph "AWS Infrastructure"
        F[SSM Parameter Store]
        G[S3 Bucket]
        H[CloudWatch Logs]
    end
    
    subgraph "External Services"
        I[Serper.dev API]
    end
    
    A --> C
    B --> C
    C <--> D
    C --> E
    E --> F
    E --> I
    E --> H
    G --> C
    
    style A fill:#e1f5fe
    style B fill:#e1f5fe
    style C fill:#fff3e0
    style D fill:#fff3e0
    style E fill:#f3e5f5
    style F fill:#e8f5e9
    style G fill:#e8f5e9
    style H fill:#e8f5e9
    style I fill:#ffebee
```

### Detailed Sequence Flow

```mermaid
sequenceDiagram
    participant U as User
    participant BA as Bedrock Agent
    participant LLM as Claude 3 Sonnet
    participant AG as Action Group
    participant LF as Lambda Function
    participant SSM as SSM Store
    participant API as Serper API
    
    Note over U,API: User Query Processing
    U->>BA: "Find gaming chairs under $300"
    BA->>LLM: Analyze intent with tool definitions
    LLM->>LLM: Parse query & identify tool need
    LLM-->>BA: Tool invocation decision
    
    Note over BA,API: Tool Execution
    BA->>AG: Route to ShoppingActions
    AG->>LF: Invoke with Bedrock event format
    LF->>LF: Parse request body
    LF->>SSM: GetParameter("/serper/key")
    SSM-->>LF: Return encrypted API key
    LF->>API: POST /shopping with query
    API-->>LF: Return product array
    LF->>LF: Transform to SearchHit format
    LF-->>AG: Return Bedrock response format
    AG-->>BA: Tool execution result
    
    Note over BA,U: Response Generation
    BA->>LLM: Process tool results
    LLM->>LLM: Format and sort results
    LLM-->>BA: Final response
    BA-->>U: Formatted product list
```

## Component Details

### 1. CDK Infrastructure Stack

```mermaid
graph LR
    subgraph "WebShopAgentDemoStack"
        A[SSM Parameter</br>/serper/key]
        B[Lambda Role]
        C[Agent Role]
        D[Lambda Function]
        E[S3 Asset</br>openapi.yml]
        
        B --> A
        B --> D
        C --> D
        C --> F[Bedrock Model]
        D --> E
    end
    
    style A fill:#e8f5e9
    style B fill:#fff3e0
    style C fill:#fff3e0
    style D fill:#f3e5f5
    style E fill:#e1f5fe
```

**Key Components:**
- **SSM Parameter**: Stores encrypted Serper API key
- **Lambda Role**: Execution role with SSM read permissions
- **Agent Role**: Allows Bedrock to invoke Lambda and models
- **Lambda Function**: Python 3.11 runtime with 30s timeout
- **S3 Asset**: OpenAPI specification for tool description

### 2. Lambda Function Architecture

```mermaid
flowchart TD
    A[Lambda Handler] --> B{Parse Event}
    B --> C[Extract Parameters]
    C --> D[Get API Key from SSM]
    D --> E[Call Serper API]
    E --> F{API Response OK?}
    F -->|Yes| G[Transform Results]
    F -->|No| H[Return Error]
    G --> I[Build SearchHits]
    I --> J[Return Bedrock Format]
    H --> J
    
    style A fill:#f3e5f5
    style D fill:#e8f5e9
    style E fill:#ffebee
    style J fill:#e1f5fe
```

### 3. Request/Response Format

#### Bedrock Agent Request to Lambda:
```json
{
  "messageVersion": "1.0",
  "agent": {
    "name": "WebShopper",
    "id": "AGENT_ID",
    "alias": "ALIAS_ID"
  },
  "actionGroup": "ShoppingActions",
  "apiPath": "/search",
  "httpMethod": "POST",
  "requestBody": {
    "content": {
      "application/json": {
        "properties": [
          {
            "name": "query",
            "type": "string",
            "value": "gaming chair under $300"
          },
          {
            "name": "top_k",
            "type": "integer",
            "value": "10"
          }
        ]
      }
    }
  }
}
```

#### Lambda Response to Bedrock:
```json
{
  "response": {
    "actionGroup": "ShoppingActions",
    "apiPath": "/search",
    "httpMethod": "POST",
    "httpStatusCode": 200,
    "responseBody": {
      "application/json": {
        "body": "[{\"title\":\"...\",\"url\":\"...\",\"priceUSD\":99.99,\"rating\":4.5,\"source\":\"...\"}]"
      }
    }
  }
}
```

## Data Flow

### Product Search Flow

```mermaid
stateDiagram-v2
    [*] --> UserQuery: User inputs search
    UserQuery --> AgentProcessing: Bedrock receives query
    AgentProcessing --> IntentRecognition: Claude analyzes intent
    IntentRecognition --> ToolSelection: Identifies SearchProducts need
    ToolSelection --> LambdaInvocation: Executes tool
    LambdaInvocation --> APIKeyRetrieval: Gets Serper key
    APIKeyRetrieval --> SerperAPICall: Searches products
    SerperAPICall --> ResultProcessing: Transforms data
    ResultProcessing --> ResponseFormatting: Builds response
    ResponseFormatting --> UserResponse: Returns to user
    UserResponse --> [*]
    
    SerperAPICall --> ErrorHandling: API failure
    ErrorHandling --> UserResponse: Error message
```

## API Specifications

### OpenAPI Schema Structure

```yaml
openapi: 3.0.3
info:
  title: WebSearchAPI
  version: "1.0"
paths:
  /search:
    description: Searches for products across multiple retailers
    post:
      operationId: SearchProducts
      requestBody:
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/SearchReq"
      responses:
        "200":
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: "#/components/schemas/SearchHit"
```

### Tool Integration Points

```mermaid
graph TD
    subgraph "Bedrock Agent Configuration"
        A[Agent Instructions]
        B[Action Group]
        C[API Schema S3 URL]
        D[Lambda ARN]
    end
    
    subgraph "Runtime Execution"
        E[Parse OpenAPI]
        F[Validate Parameters]
        G[Invoke Lambda]
        H[Process Response]
    end
    
    A --> E
    B --> F
    C --> E
    D --> G
    F --> G
    G --> H
```

## Security Model

### IAM Permission Flow

```mermaid
graph TB
    subgraph "Principal: Bedrock Service"
        A[bedrock.amazonaws.com]
    end
    
    subgraph "Agent Role Permissions"
        B[lambda:InvokeFunction]
        C[bedrock:InvokeModel]
    end
    
    subgraph "Lambda Role Permissions"
        D[ssm:GetParameter]
        E[logs:CreateLogGroup]
        F[logs:CreateLogStream]
        G[logs:PutLogEvents]
    end
    
    subgraph "Resources"
        H[SearchProductsFn]
        I[Claude 3 Sonnet]
        J[/serper/key]
        K[CloudWatch Logs]
    end
    
    A --> B
    A --> C
    B --> H
    C --> I
    D --> J
    E --> K
    F --> K
    G --> K
```

### Security Best Practices

1. **API Key Storage**: Encrypted in SSM Parameter Store
2. **Least Privilege**: Minimal IAM permissions
3. **Resource Policies**: Lambda has explicit Bedrock invoke permission
4. **No Hardcoded Secrets**: All sensitive data externalized
5. **Scoped Access**: Agent can only invoke specific Lambda and model

## Deployment Process

### CDK Deployment Flow

```mermaid
flowchart LR
    A[cdk synth] --> B[Generate CFN Template]
    B --> C[cdk deploy]
    C --> D{Bootstrap?}
    D -->|Yes| E[Create CDK Toolkit Stack]
    D -->|No| F[Deploy Stack]
    E --> F
    F --> G[Create Resources]
    G --> H[Output ARNs/URLs]
    
    subgraph "Manual Steps"
        I[Update SSM Parameter]
        J[Create Bedrock Agent]
        K[Configure Action Group]
    end
    
    H --> I
    I --> J
    J --> K
```

### Lambda Deployment Options

```mermaid
graph TD
    A{Docker Available?}
    A -->|Yes| B[CDK Bundling]
    A -->|No| C[Manual Bundling]
    
    B --> D[Auto Package]
    C --> E[Create lambda-deployment/]
    C --> F[pip install -t]
    C --> G[Copy source files]
    
    D --> H[Deploy]
    E --> H
    F --> H
    G --> H
```

## Troubleshooting Guide

### Common Issues Flow

```mermaid
flowchart TD
    A[Error Occurs] --> B{Error Type?}
    
    B -->|Rate Limit| C[429 Error]
    C --> D[Wait 30-60s]
    C --> E[Request Quota Increase]
    
    B -->|Access Denied| F[403 Error]
    F --> G{Which Service?}
    G -->|Lambda| H[Check Agent Role]
    G -->|Bedrock| I[Check Model Access]
    G -->|SSM| J[Check Lambda Role]
    
    B -->|Timeout| K[Lambda Timeout]
    K --> L[Check API Key]
    K --> M[Check Network]
    
    B -->|Schema Error| N[OpenAPI Issue]
    N --> O[Redeploy Stack]
    N --> P[Update Agent Config]
    
    style C fill:#ffebee
    style F fill:#ffebee
    style K fill:#ffebee
    style N fill:#ffebee
```

### Debug Information Flow

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant CLI as CLI Tools
    participant CW as CloudWatch
    participant Agent as Bedrock Agent
    
    Dev->>CLI: Run test_agent.py --debug
    CLI->>Agent: Invoke with trace enabled
    Agent-->>CLI: Return trace events
    CLI-->>Dev: Display trace
    
    Dev->>CLI: Check logs
    CLI->>CW: Query log group
    CW-->>CLI: Return log events
    CLI-->>Dev: Display logs
    
    Note over Dev,CW: Trace shows decision flow
    Note over Dev,CW: Logs show execution details
```

## Performance Optimization

### Request Flow Optimization

```mermaid
graph LR
    subgraph "Current Flow"
        A1[User Query] --> B1[Bedrock Agent]
        B1 --> C1[Claude 3]
        C1 --> D1[Lambda]
        D1 --> E1[Serper API]
    end
    
    subgraph "Optimized Flow"
        A2[User Query] --> B2[Direct Lambda]
        B2 --> C2[Serper API]
        B2 -.-> D2[Cache Layer]
    end
    
    style A1 fill:#ffebee
    style A2 fill:#e8f5e9
```

**Optimization Strategies:**
1. **Direct Lambda Testing**: Bypass Bedrock for development
2. **Response Caching**: Store frequent searches
3. **Batch Requests**: Group similar queries
4. **Connection Pooling**: Reuse HTTP connections
5. **Cold Start Mitigation**: Keep Lambda warm

## Monitoring and Observability

### Metrics Collection Points

```mermaid
graph TB
    subgraph "Application Metrics"
        A[Request Count]
        B[Response Time]
        C[Error Rate]
        D[API Usage]
    end
    
    subgraph "Infrastructure Metrics"
        E[Lambda Duration]
        F[Lambda Errors]
        G[Lambda Throttles]
        H[Memory Usage]
    end
    
    subgraph "Business Metrics"
        I[Search Queries]
        J[Product Categories]
        K[Price Ranges]
        L[User Sessions]
    end
    
    A --> M[CloudWatch Dashboard]
    B --> M
    C --> M
    D --> M
    E --> M
    F --> M
    G --> M
    H --> M
    I --> N[Custom Analytics]
    J --> N
    K --> N
    L --> N
```

---

This documentation provides a comprehensive technical overview of the AWS Bedrock Agent Product Search system. For implementation details, refer to the source code and inline documentation.