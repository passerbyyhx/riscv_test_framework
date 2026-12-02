"""Compute actual values; independent expectations are held by the worker."""

def run_tests(data, context):
    for case in data["cases"]:
        values = case["input"]
        yield {"id": case["id"], "actual": values["a"] + values["b"]}
