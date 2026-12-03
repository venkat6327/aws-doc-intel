from pathlib import Path
from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_cognito as cognito,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
    aws_lambda as _lambda,
    aws_lambda_event_sources as lambda_events,
    aws_logs as logs,
    aws_s3 as s3,
    aws_s3_notifications as s3n,
    aws_sqs as sqs,
)
from constructs import Construct


class InfrastructureStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        env_name: str = "dev",
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        is_prod = env_name == "prod"
        removal_policy = RemovalPolicy.RETAIN if is_prod else RemovalPolicy.DESTROY
        log_retention = logs.RetentionDays.ONE_MONTH if is_prod else logs.RetentionDays.ONE_WEEK

        # Path to backend/lambda_handlers relative to infrastructure/
        handlers_dir = str(Path(__file__).resolve().parents[2] / "backend" / "lambda_handlers")

        # ------------------------------------------------------------------
        # 1. Amazon S3 Bucket (PDFs & FAISS Vector Indexes)
        # ------------------------------------------------------------------
        self.documents_bucket = s3.Bucket(
            self,
            "DocumentsBucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            versioned=is_prod,
            removal_policy=removal_policy,
            auto_delete_objects=not is_prod,
            cors=[
                s3.CorsRule(
                    allowed_methods=[s3.HttpMethods.PUT, s3.HttpMethods.GET],
                    allowed_origins=["*"] if not is_prod else ["https://yourdomain.com"],
                    allowed_headers=["*"],
                    max_age=3000,
                )
            ],
        )

        # ------------------------------------------------------------------
        # 2. Amazon SQS Queue + Dead Letter Queue (Async PDF Ingestion)
        # ------------------------------------------------------------------
        self.ingestion_dlq = sqs.Queue(
            self,
            "IngestionDLQ",
            queue_name=f"doc-intel-ingestion-dlq-{env_name}",
            retention_period=Duration.days(14),
            encryption=sqs.QueueEncryption.SQS_MANAGED,
        )

        self.ingestion_queue = sqs.Queue(
            self,
            "IngestionQueue",
            queue_name=f"doc-intel-ingestion-queue-{env_name}",
            visibility_timeout=Duration.seconds(180),
            encryption=sqs.QueueEncryption.SQS_MANAGED,
            dead_letter_queue=sqs.DeadLetterQueue(
                max_receive_count=3,
                queue=self.ingestion_dlq,
            ),
        )

        self.documents_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.SqsDestination(self.ingestion_queue),
            s3.NotificationKeyFilter(prefix="users/", suffix=".pdf"),
        )

        # ------------------------------------------------------------------
        # 3. Amazon DynamoDB Single-Table
        # ------------------------------------------------------------------
        self.main_table = dynamodb.Table(
            self,
            "MainTable",
            table_name=f"doc-intel-main-{env_name}",
            partition_key=dynamodb.Attribute(name="PK", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="SK", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=is_prod
            ),
            removal_policy=removal_policy,
        )

        # ------------------------------------------------------------------
        # 4. Amazon Cognito User Pool & App Client
        # ------------------------------------------------------------------
        self.user_pool = cognito.UserPool(
            self,
            "UserPool",
            user_pool_name=f"doc-intel-users-{env_name}",
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=False,
            ),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            removal_policy=removal_policy,
        )

        self.user_pool_client = self.user_pool.add_client(
            "WebAppClient",
            user_pool_client_name=f"doc-intel-web-{env_name}",
            auth_flows=cognito.AuthFlow(user_password=True, user_srp=True),
            generate_secret=False,
        )

        # ------------------------------------------------------------------
        # 5. CloudWatch Log Groups & AWS Lambda Functions
        # ------------------------------------------------------------------
        common_env = {
            "ENVIRONMENT": env_name,
            "S3_BUCKET_NAME": self.documents_bucket.bucket_name,
            "DYNAMODB_TABLE_NAME": self.main_table.table_name,
            "BEDROCK_EMBEDDING_MODEL_ID": "amazon.titan-embed-text-v2:0",
            "BEDROCK_CHAT_MODEL_ID": "anthropic.claude-3-5-haiku-20241022-v1:0",
        }

        api_log_group = logs.LogGroup(
            self,
            "ApiLambdaLogs",
            log_group_name=f"/aws/lambda/doc-intel-api-{env_name}",
            retention=log_retention,
            removal_policy=removal_policy,
        )

        self.api_lambda = _lambda.Function(
            self,
            "ApiLambda",
            function_name=f"doc-intel-api-{env_name}",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="api_handler.handler",
            code=_lambda.Code.from_asset(handlers_dir),
            memory_size=512,
            timeout=Duration.seconds(29),
            environment=common_env,
            log_group=api_log_group,
        )

        worker_log_group = logs.LogGroup(
            self,
            "WorkerLambdaLogs",
            log_group_name=f"/aws/lambda/doc-intel-worker-{env_name}",
            retention=log_retention,
            removal_policy=removal_policy,
        )

        self.worker_lambda = _lambda.Function(
            self,
            "WorkerLambda",
            function_name=f"doc-intel-worker-{env_name}",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="worker_handler.handler",
            code=_lambda.Code.from_asset(handlers_dir),
            memory_size=1024,
            timeout=Duration.seconds(60),
            environment=common_env,
            log_group=worker_log_group,
        )

        # Connect SQS queue to Worker Lambda
        self.worker_lambda.add_event_source(
            lambda_events.SqsEventSource(self.ingestion_queue, batch_size=1)
        )

        # ------------------------------------------------------------------
        # 6. Least-Privilege IAM Permissions
        # ------------------------------------------------------------------
        self.documents_bucket.grant_read_write(self.api_lambda)
        self.documents_bucket.grant_read_write(self.worker_lambda)
        self.main_table.grant_read_write_data(self.api_lambda)
        self.main_table.grant_read_write_data(self.worker_lambda)

        bedrock_policy = iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[
                "arn:aws:bedrock:us-east-1::foundation-model/amazon.titan-embed-text-v2:0",
                "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-*",
            ],
        )
        self.api_lambda.add_to_role_policy(bedrock_policy)
        self.worker_lambda.add_to_role_policy(bedrock_policy)

        # ------------------------------------------------------------------
        # 7. Amazon API Gateway (REST API + CORS)
        # ------------------------------------------------------------------
        # ------------------------------------------------------------------
        # 7. Amazon API Gateway (REST API + Cognito JWT Authorizer + CORS)
        # ------------------------------------------------------------------
        self.cognito_authorizer = apigw.CognitoUserPoolsAuthorizer(
            self,
            "CognitoAuthorizer",
            cognito_user_pools=[self.user_pool],
        )

        self.api = apigw.LambdaRestApi(
            self,
            "DocIntelApi",
            rest_api_name=f"doc-intel-api-{env_name}",
            handler=self.api_lambda,
            proxy=False,
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS if not is_prod else ["https://yourdomain.com"],
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "Authorization"],
            ),
        )

        # Public health check (no auth required)
        health_resource = self.api.root.add_resource("health")
        health_resource.add_method("GET")

        # All other routes require a valid Cognito JWT
        proxy_resource = self.api.root.add_resource("{proxy+}")
        proxy_resource.add_method(
            "ANY",
            authorizer=self.cognito_authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO,
        )

        # ------------------------------------------------------------------
        # CloudFormation Outputs
        # ------------------------------------------------------------------
        CfnOutput(self, "ApiUrl", value=self.api.url)
        CfnOutput(self, "BucketName", value=self.documents_bucket.bucket_name)
        CfnOutput(self, "TableName", value=self.main_table.table_name)
        CfnOutput(self, "QueueUrl", value=self.ingestion_queue.queue_url)
        CfnOutput(self, "UserPoolId", value=self.user_pool.user_pool_id)
        CfnOutput(self, "UserPoolClientId", value=self.user_pool_client.user_pool_client_id)