from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_cognito as cognito,
    aws_dynamodb as dynamodb,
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
            visibility_timeout=Duration.seconds(180),  # 3x Worker Lambda timeout
            encryption=sqs.QueueEncryption.SQS_MANAGED,
            dead_letter_queue=sqs.DeadLetterQueue(
                max_receive_count=3,
                queue=self.ingestion_dlq,
            ),
        )

        # Trigger SQS automatically whenever a .pdf is uploaded under users/
        self.documents_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.SqsDestination(self.ingestion_queue),
            s3.NotificationKeyFilter(prefix="users/", suffix=".pdf"),
        )

        # ------------------------------------------------------------------
        # 3. Amazon DynamoDB Single-Table (Users, Docs, Conversations, Messages)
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
        # 4. Amazon Cognito User Pool & App Client (JWT Auth)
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
            generate_secret=False,  # Public browser SPAs must not use a client secret
        )

        # ------------------------------------------------------------------
        # CloudFormation Outputs (printed after cdk deploy)
        # ------------------------------------------------------------------
        CfnOutput(self, "BucketName", value=self.documents_bucket.bucket_name)
        CfnOutput(self, "TableName", value=self.main_table.table_name)
        CfnOutput(self, "QueueUrl", value=self.ingestion_queue.queue_url)
        CfnOutput(self, "UserPoolId", value=self.user_pool.user_pool_id)
        CfnOutput(self, "UserPoolClientId", value=self.user_pool_client.user_pool_client_id)