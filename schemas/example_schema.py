import pandera.pandas as pa

example_schema = pa.DataFrameSchema({
    "id": pa.Column(int, pa.Check.greater_than(0)),
    "name": pa.Column(str, pa.Check.str_length(1, 100)),
    "value": pa.Column(float, nullable=True),
})
