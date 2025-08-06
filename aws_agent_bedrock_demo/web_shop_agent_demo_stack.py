from aws_cdk import (
    Stack,
    CfnOutput,
    Duration,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_ssm as ssm,
    aws_s3_assets as s3_assets,
)
from constructs import Construct


class WebShopAgentDemoStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create SSM Parameter for Serper API key
        serper_api_param = ssm.StringParameter(
            self, "SerperApiKey",
            parameter_name="/serper/key",
            description="Serper API key for product search",
            string_value="REPLACE_ME"  # Placeholder value
        )

        # Create Lambda execution role
        lambda_role = iam.Role(
            self, "LambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaBasicExecutionRole")
            ]
        )

        # Grant Lambda permission to read the SSM parameter
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["ssm:GetParameter"],
                resources=[serper_api_param.parameter_arn]
            )
        )

        # Create Lambda function without Docker bundling
        search_products_fn = lambda_.Function(
            self, "SearchProductsFn",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="search_products.handler",
            code=lambda_.Code.from_asset("lambda-deployment"),
            role=lambda_role,
            timeout=Duration.seconds(30),
            environment={
                "SERPER_KEY": "/serper/key"
            }
        )

        # Add resource-based policy to Lambda to allow Bedrock to invoke it
        search_products_fn.add_permission(
            "AllowBedrockInvoke",
            principal=iam.ServicePrincipal("bedrock.amazonaws.com"),
            action="lambda:InvokeFunction"
        )

        # Create Bedrock Agent role
        agent_role = iam.Role(
            self, "AgentRole",
            assumed_by=iam.ServicePrincipal("bedrock.amazonaws.com"),
        )
        
        # Add policy to invoke the Lambda function
        agent_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["lambda:InvokeFunction"],
                resources=[search_products_fn.function_arn],
            )
        )

        # Add policy to invoke the Bedrock model
        agent_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["bedrock:InvokeModel"],
                resources=[f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"],
            )
        )

        # Create S3 asset for OpenAPI specification
        openapi_asset = s3_assets.Asset(
            self, "OpenApi",
            path="openapi.yml"
        )

        # Stack outputs
        CfnOutput(
            self, "LambdaArn",
            value=search_products_fn.function_arn,
            export_name=f"{self.stack_name}-LambdaArn"
        )

        CfnOutput(
            self, "AgentRoleArn",
            value=agent_role.role_arn,
            export_name=f"{self.stack_name}-AgentRoleArn"
        )

        CfnOutput(
            self, "LambdaRoleArn",
            value=lambda_role.role_arn,
            export_name=f"{self.stack_name}-LambdaRoleArn"
        )

        # Export OpenAPI S3 URL
        self.export_value(
            openapi_asset.s3_object_url,
            name="OpenApiS3Url"
        )
