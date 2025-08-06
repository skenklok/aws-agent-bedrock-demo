import aws_cdk as core
import aws_cdk.assertions as assertions

from aws_agent_bedrock_demo.aws_agent_bedrock_demo_stack import AwsAgentBedrockDemoStack

# example tests. To run these tests, uncomment this file along with the example
# resource in aws_agent_bedrock_demo/aws_agent_bedrock_demo_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = AwsAgentBedrockDemoStack(app, "aws-agent-bedrock-demo")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
