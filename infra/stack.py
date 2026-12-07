from pathlib import Path
from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_apigateway as apigw,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
    aws_logs as logs,
)
from constructs import Construct


class PeyWordPressBountyStack(Stack):
    """
    Infraestructura 100% AWS CDK para el WordPress / WooCommerce Bounty de pey:
    - 3 tablas DynamoDB (órdenes + GSI PeyRefIndex, idempotencia webhooks y tiendas conectadas).
    - 4 AWS Lambdas en Python 3.12 (health, creación de cobros firmados, consulta y webhook pey) con LogGroup de 1 mes.
    - API Gateway REST API con CORS, throttling y CfnOutputs listos para configurar WordPress.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        orders_table = dynamodb.Table(
            self,
            "PeyWpOrdersTable",
            table_name="pey-wp-codi-orders",
            partition_key=dynamodb.Attribute(
                name="orderRef", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.DESTROY,
        )

        orders_table.add_global_secondary_index(
            index_name="PeyRefIndex",
            partition_key=dynamodb.Attribute(
                name="peyRef", type=dynamodb.AttributeType.STRING
            ),
            projection_type=dynamodb.ProjectionType.ALL,
        )

        webhooks_table = dynamodb.Table(
            self,
            "PeyWpWebhooksTable",
            table_name="pey-wp-codi-webhooks",
            partition_key=dynamodb.Attribute(
                name="webhookId", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            time_to_live_attribute="ttl",
            removal_policy=RemovalPolicy.DESTROY,
        )

        stores_table = dynamodb.Table(
            self,
            "PeyWpStoresTable",
            table_name="pey-wp-codi-stores",
            partition_key=dynamodb.Attribute(
                name="storeId", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
        )

        lambda_src = str(Path(__file__).resolve().parent.parent / "backend" / "lambdas")

        common_env = {
            "ORDERS_TABLE": orders_table.table_name,
            "WEBHOOKS_TABLE": webhooks_table.table_name,
            "STORES_TABLE": stores_table.table_name,
            "PEY_BASE_URL": "https://api.pey.mx",
            "PEY_API_KEY": self.node.try_get_context("peyApiKey") or "",
            "PEY_WEBHOOK_SECRET": self.node.try_get_context("peyWebhookSecret") or "",
            "WP_CALLBACK_SECRET": self.node.try_get_context("wpCallbackSecret") or "change-me-wp-secret",
        }

        def make_lambda(logical_id: str, handler_name: str) -> _lambda.Function:
            log_group = logs.LogGroup(
                self,
                f"{logical_id}LogGroup",
                retention=logs.RetentionDays.ONE_MONTH,
                removal_policy=RemovalPolicy.DESTROY,
            )
            return _lambda.Function(
                self,
                logical_id,
                runtime=_lambda.Runtime.PYTHON_3_12,
                handler=handler_name,
                code=_lambda.Code.from_asset(lambda_src),
                timeout=Duration.seconds(15),
                memory_size=256,
                log_group=log_group,
                environment=common_env,
            )

        health_fn = make_lambda("HealthFunction", "handlers.health_check")
        create_charge_fn = make_lambda("CreateChargeFunction", "handlers.create_charge")
        get_status_fn = make_lambda("GetStatusFunction", "handlers.get_charge_status")
        webhook_fn = make_lambda("PeyWebhookFunction", "handlers.handle_pey_webhook")

        orders_table.grant_read_write_data(create_charge_fn)
        orders_table.grant_read_write_data(get_status_fn)
        orders_table.grant_read_write_data(webhook_fn)
        webhooks_table.grant_read_write_data(webhook_fn)
        stores_table.grant_read_write_data(create_charge_fn)
        stores_table.grant_read_data(health_fn)

        api = apigw.RestApi(
            self,
            "PeyWordPressApi",
            rest_api_name="pey-wordpress-codi-api",
            description="Backend serverless en Python para pasarela CoDi® (pey) en WordPress / WooCommerce",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                throttling_rate_limit=50,
                throttling_burst_limit=100,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=["GET", "POST", "OPTIONS"],
                allow_headers=[
                    "Content-Type",
                    "X-Pey-Wp-Secret",
                    "X-Pey-Wp-Signature",
                    "X-Pey-Wp-Timestamp",
                    "Authorization",
                ],
            ),
        )

        health_res = api.root.add_resource("health")
        health_res.add_method("GET", apigw.LambdaIntegration(health_fn))

        charges_res = api.root.add_resource("charges")
        charges_res.add_method("POST", apigw.LambdaIntegration(create_charge_fn))

        charge_by_ref = charges_res.add_resource("{orderRef}")
        charge_by_ref.add_method("GET", apigw.LambdaIntegration(get_status_fn))

        webhooks_res = api.root.add_resource("webhooks").add_resource("pey")
        webhooks_res.add_method("POST", apigw.LambdaIntegration(webhook_fn))

        base_url = api.url.rstrip("/")
        CfnOutput(self, "ApiBaseUrl", value=base_url)
        CfnOutput(self, "HealthUrl", value=f"{base_url}/health")
        CfnOutput(self, "PeyWebhookUrl", value=f"{base_url}/webhooks/pey")
        CfnOutput(self, "OrdersTableName", value=orders_table.table_name)
        CfnOutput(self, "WebhooksTableName", value=webhooks_table.table_name)
        CfnOutput(self, "StoresTableName", value=stores_table.table_name)
