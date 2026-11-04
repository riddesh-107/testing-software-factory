def divide(a, b):
    return a / b


def lambda_handler(event, context):
    a = event.get("a", 10)
    b = event.get("b", 0)  # default 0 -> ZeroDivisionError on purpose
    return {"statusCode": 200, "ans": divide(a, b)}
