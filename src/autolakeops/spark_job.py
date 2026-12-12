"""AWS Glue/PySpark adapter. Install the optional spark extra to run this module."""
from .transform import transform_rows


def run_spark(input_path: str, output_path: str) -> None:
    from pyspark.sql import SparkSession
    spark = SparkSession.builder.appName("AutoLakeOpsTransform").getOrCreate()
    frame = spark.read.option("header", True).csv(input_path)
    frame.createOrReplaceTempView("orders")
    transformed = frame.selectExpr("trim(order_id) as order_id", "trim(customer_id) as customer_id", "order_date", "cast(amount as decimal(18,2)) as amount", "upper(currency) as currency")
    transformed.write.mode("overwrite").option("header", True).csv(output_path)
    spark.stop()
