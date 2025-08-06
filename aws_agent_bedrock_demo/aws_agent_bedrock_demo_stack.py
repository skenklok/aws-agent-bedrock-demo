from aws_cdk import (
    Stack,
    CfnOutput,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_ssm as ssm,
)
from constructs import Construct


class AwsAgentBedrockDemoStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create SSM Parameter for SERP API key
        serp_api_param = ssm.StringParameter(
            self, "SerpApiKey",
            parameter_name="/serpapi/key",
            description="SERP API key for product search",
            string_value="REPLACE_WITH_ACTUAL_KEY"  # Placeholder value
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
        serp_api_param.grant_read(lambda_role)

        # Create Lambda function
        search_products_fn = lambda_.Function(
            self, "SearchProductsFn",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="search_products.handler",
            code=lambda_.Code.from_asset("lambda"),
            role=lambda_role,
            environment={
                "SERP_PARAM": "/serpapi/key"
            }
        )

        # Create Bedrock Agent role
        agent_role = iam.Role(
            self, "AgentRole",
            assumed_by=iam.ServicePrincipal("bedrock.amazonaws.com"),
            inline_policies={
                "InvokeLambdaPolicy": iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            effect=iam.Effect.ALLOW,
                            actions=["lambda:InvokeFunction"],
                            resources=[search_products_fn.function_arn]
                        )
                    ]
                )
            }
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